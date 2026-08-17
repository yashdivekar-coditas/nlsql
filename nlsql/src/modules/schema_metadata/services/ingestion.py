import hashlib
import json
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.core.db.session import async_session_factory
from src.core.logger import LOGGER
from src.core.security import decrypt_password
from src.modules.connection.models import Connection

from ..models.schema_metadata import SchemaMetadata
from .enricher import SchemaEnricher
from .introspector import SchemaIntrospector


class SchemaIngestionManager:
    @classmethod
    def calculate_checksum(cls, schema_data: dict) -> str:
        serialized = json.dumps(schema_data, sort_keys=True)
        return hashlib.sha256(serialized.encode()).hexdigest()

    @classmethod
    def build_relationship_graph(cls, schema_data: dict) -> dict:
        graph = {}
        for table_name, table_info in schema_data.items():
            graph[table_name] = []
            for fk in table_info.get("foreign_keys", []):
                graph[table_name].append(
                    {
                        "from_columns": fk["constrained_columns"],
                        "to_table": fk["referred_table"],
                        "to_columns": fk["referred_columns"],
                    }
                )
        return graph

    @classmethod
    async def run_async_ingestion(cls, connection_id: UUID) -> None:
        """Fully async pipeline executed in background to prevent blocking HTTP threads."""
        LOGGER.info("Schema Ingestion Task started for connection %s", connection_id)

        # We must open a fresh transaction-managed session since HTTP session is closed
        async with async_session_factory() as session:
            try:
                # 1. Fetch connection WITH all relationships eagerly loaded.
                #    Accessing .direct_config / .indirect_config / .llm_configs
                #    via lazy-loading fails with MissingGreenlet in async tasks.
                stmt_conn = (
                    select(Connection)
                    .where(
                        Connection.id == connection_id,
                        Connection.deleted_at.is_(None),
                    )
                    .options(
                        selectinload(Connection.direct_config),
                        selectinload(Connection.indirect_config),
                        selectinload(Connection.llm_configs),
                    )
                )
                db_conn = (await session.execute(stmt_conn)).scalars().first()
                if not db_conn:
                    LOGGER.error(
                        "Connection %s not found for background schema ingestion",
                        connection_id,
                    )
                    return

                # Load or create metadata record in 'ingesting' status
                stmt = select(SchemaMetadata).where(
                    SchemaMetadata.connection_id == connection_id,
                    SchemaMetadata.deleted_at.is_(None),
                )
                db_meta = (await session.execute(stmt)).scalars().first()
                if not db_meta:
                    db_meta = SchemaMetadata(
                        connection_id=connection_id,
                        status="ingesting",
                        tables_json={},
                        drift_checksum="",
                    )
                    session.add(db_meta)
                    await session.flush()
                else:
                    db_meta.status = "ingesting"
                    await session.flush()

                # 2. Check connection type
                if db_conn.type == "indirect":
                    import httpx

                    cfg = db_conn.indirect_config
                    headers = {}
                    if cfg.encrypted_auth_token:
                        token = decrypt_password(cfg.encrypted_auth_token)
                        headers["Authorization"] = f"Bearer {token}"

                    payload = {
                        "action": "ingest_schema",
                        "connection_id": str(connection_id),
                    }
                    LOGGER.info(
                        "Triggering remote schema ingestion for indirect connection %s via callback",
                        connection_id,
                    )

                    try:
                        async with httpx.AsyncClient() as client:
                            await client.post(
                                cfg.callback_url,
                                json=payload,
                                headers=headers,
                                timeout=30.0,
                            )
                    except Exception as http_err:
                        LOGGER.error(
                            "Failed to notify callback URL for connection %s: %s",
                            connection_id,
                            http_err,
                        )
                        db_meta.status = "failed"
                        await session.commit()
                        return

                    await session.commit()
                    return

                # 3. Introspect direct database schema structure
                password = (
                    decrypt_password(db_conn.direct_config.encrypted_password)
                    if db_conn.direct_config.encrypted_password
                    else ""
                )
                cfg = db_conn.direct_config
                tables_json = await SchemaIntrospector.introspect(
                    cfg.host, cfg.port, cfg.db_name, cfg.username, password
                )

                checksum = cls.calculate_checksum(tables_json)
                if db_meta.drift_checksum == checksum and db_meta.status == "ready":
                    LOGGER.info(
                        "No schema drift detected for connection %s. Ingestion skipped.",
                        connection_id,
                    )
                    db_meta.status = "ready"
                    await session.commit()
                    return

                # 3. Profiling (deactivated by default; returns empty metadata)
                profiling_json = {}

                # 4. FK Join relationships
                relations_json = cls.build_relationship_graph(tables_json)

                # 5. Semantic enrichment via LLM
                conn_llm = next(
                    (c for c in db_conn.llm_configs if c.agent_role == "default"), None
                )
                provider = conn_llm.provider if conn_llm else None
                api_key = (
                    decrypt_password(conn_llm.encrypted_api_key)
                    if conn_llm and conn_llm.encrypted_api_key
                    else None
                )
                model_name = conn_llm.model_name if conn_llm else None

                enrichment_json = await SchemaEnricher.enrich(
                    tables_json, profiling_json, provider, api_key, model_name
                )

                # 6. Save ingested schema state
                db_meta.tables_json = tables_json
                db_meta.profiling_json = profiling_json
                db_meta.relationship_graph_json = relations_json
                db_meta.enrichment_json = enrichment_json
                db_meta.drift_checksum = checksum
                db_meta.error_message = None  # clear any previous failure

                # Progress status to verification checkpoint
                db_meta.status = "awaiting_verification"
                await session.commit()
                LOGGER.info(
                    "Schema Ingestion Task completed successfully for connection %s",
                    connection_id,
                )
            except Exception as exc:
                import traceback

                error_detail = traceback.format_exc()
                LOGGER.error(
                    "Background schema ingestion failed for connection %s:\n%s",
                    connection_id,
                    error_detail,
                )
                # Persist failure reason so it's visible via the API
                # (GET /schema_metadatas/connections/{id} will return error_message)
                async with async_session_factory() as fail_session:
                    stmt_fail = select(SchemaMetadata).where(
                        SchemaMetadata.connection_id == connection_id,
                        SchemaMetadata.deleted_at.is_(None),
                    )
                    db_meta_fail = (
                        (await fail_session.execute(stmt_fail)).scalars().first()
                    )
                    if db_meta_fail:
                        db_meta_fail.status = "failed"
                        db_meta_fail.error_message = str(exc)
                        await fail_session.commit()
                    else:
                        LOGGER.error(
                            "Could not update schema_metadata status to 'failed' "
                            "for connection %s — record not found",
                            connection_id,
                        )
