import uuid
from uuid import UUID

from src.core.exceptions import BadRequestError, NotFoundError
from src.core.security import encrypt_password
from src.shared.repositories.base import BaseRepository

from ..models import (
    Connection,
    ConnectionDirectConfig,
    ConnectionIndirectConfig,
    ConnectionLLMConfig,
)
from ..schemas.connection import ConnectionCreate, ConnectionResponse, ConnectionUpdate


class ConnectionRepository(
    BaseRepository[Connection, ConnectionResponse, ConnectionCreate]
):
    def __init__(self) -> None:
        super().__init__(
            resource_model=Connection,
            resource_schema=ConnectionResponse,
            resource_create_schema=ConnectionCreate,
        )

    async def create_record_for_user(
        self, record_details: ConnectionCreate, user_id: UUID
    ) -> ConnectionResponse:
        session = self._get_session()

        db_conn = Connection(
            name=record_details.name, type=record_details.type, user_id=user_id
        )
        session.add(db_conn)
        await session.flush()

        if record_details.type == "direct":
            password_enc = encrypt_password(record_details.password)
            direct_conf = ConnectionDirectConfig(
                id=uuid.uuid4(),
                connection_id=db_conn.id,
                host=record_details.host,
                port=record_details.port,
                db_name=record_details.db_name,
                username=record_details.username,
                encrypted_password=password_enc,
            )
            session.add(direct_conf)
        else:
            auth_enc = (
                encrypt_password(record_details.auth_token)
                if record_details.auth_token
                else None
            )
            indirect_conf = ConnectionIndirectConfig(
                id=uuid.uuid4(),
                connection_id=db_conn.id,
                callback_url=record_details.callback_url,
                encrypted_auth_token=auth_enc,
            )
            session.add(indirect_conf)

        agents = {
            "default": getattr(record_details, "llm", None),
            "generator": getattr(record_details, "generator", None),
            "validator": getattr(record_details, "validator", None),
            "summarizer": getattr(record_details, "summarizer", None),
        }
        for role, config in agents.items():
            if config and config.provider:
                if not config.api_key:
                    raise BadRequestError(
                        f"API key is required for provider '{config.provider}' in role '{role}'."
                    )

                api_key_enc = encrypt_password(config.api_key)
                llm_conf = ConnectionLLMConfig(
                    id=uuid.uuid4(),
                    connection_id=db_conn.id,
                    agent_role=role,
                    provider=config.provider,
                    model_name=config.model,
                    encrypted_api_key=api_key_enc,
                )
                session.add(llm_conf)

        await session.flush()
        loaded_conn = await self.get_raw_with_configs(db_conn.id)
        return ConnectionResponse.model_validate(loaded_conn)

    async def update_record(
        self, record_id: UUID, record_details: ConnectionUpdate
    ) -> ConnectionResponse:
        session = self._get_session()
        db_conn = await session.get(Connection, record_id)
        if not db_conn or db_conn.deleted_at is not None:
            raise NotFoundError("Connection", record_id)

        if record_details.name is not None:
            db_conn.name = record_details.name

        if db_conn.type == "direct" and db_conn.direct_config:
            dc = db_conn.direct_config
            if record_details.host is not None:
                dc.host = record_details.host
            if record_details.port is not None:
                dc.port = record_details.port
            if record_details.db_name is not None:
                dc.db_name = record_details.db_name
            if record_details.username is not None:
                dc.username = record_details.username
            if record_details.password is not None:
                dc.encrypted_password = encrypt_password(record_details.password)
        elif db_conn.type == "indirect" and db_conn.indirect_config:
            ic = db_conn.indirect_config
            if record_details.callback_url is not None:
                ic.callback_url = record_details.callback_url
            if record_details.auth_token is not None:
                ic.encrypted_auth_token = encrypt_password(record_details.auth_token)

        existing_llm = {c.agent_role: c for c in db_conn.llm_configs}
        agents = {
            "default": getattr(record_details, "llm", None),
            "generator": getattr(record_details, "generator", None),
            "validator": getattr(record_details, "validator", None),
            "summarizer": getattr(record_details, "summarizer", None),
        }

        for role in ["default", "generator", "validator", "summarizer"]:
            field_name = "llm" if role == "default" else role
            if field_name not in record_details.model_fields_set:
                continue

            config = agents[role]
            if config is None:
                if role in existing_llm:
                    session.delete(existing_llm[role])
            else:
                api_key_enc = (
                    encrypt_password(config.api_key) if config.api_key else None
                )
                if role in existing_llm:
                    existing = existing_llm[role]
                    existing.provider = config.provider
                    existing.model_name = config.model
                    if api_key_enc:
                        existing.encrypted_api_key = api_key_enc
                else:
                    if not api_key_enc:
                        raise BadRequestError(
                            f"API key is required to configure provider '{config.provider}' in role '{role}'."
                        )
                    new_llm = ConnectionLLMConfig(
                        id=uuid.uuid4(),
                        connection_id=db_conn.id,
                        agent_role=role,
                        provider=config.provider,
                        model_name=config.model,
                        encrypted_api_key=api_key_enc,
                    )
                    session.add(new_llm)

        await session.flush()
        loaded_conn = await self.get_raw_with_configs(db_conn.id)
        return ConnectionResponse.model_validate(loaded_conn)

    async def get_raw_with_configs(self, connection_id: UUID) -> Connection:
        return await self._get_raw_record(
            connection_id,
            load_relations=[
                Connection.direct_config,
                Connection.indirect_config,
                Connection.llm_configs,
            ],
        )
