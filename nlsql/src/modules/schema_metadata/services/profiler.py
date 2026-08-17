import warnings

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.sql import column, table

from src.core.logger import LOGGER


class SchemaProfiler:
    """
    DEPRECATED/DEACTIVATED:
    This class has been deactivated to enforce a 'Zero-Data-Access' security model by default.
    By bypassing active profiling:
      1. We ensure the backend never queries or reads actual user data rows in the background.
      2. Ingestion remains 100% compliant with standard enterprise metadata-only security models.
      3. We prevent database overload and query timeouts on large/analytical tables.

    FUTURE WORK:
      This can be re-enabled as an opt-in, user-approval-based verification step in the UI
      to help generate high-accuracy category mappings for low-cardinality columns.
    """

    @staticmethod
    async def profile(
        host: str,
        port: int,
        db_name: str,
        username: str,
        password: str,
        schema_data: dict,
    ) -> dict:
        warnings.warn(
            "SchemaProfiler is deprecated and deactivated by default for security and performance compliance.",
            DeprecationWarning,
            stacklevel=2,
        )
        LOGGER.info("SchemaProfiler is deactivated. Skipping data profiling.")
        return {}

    @staticmethod
    async def _legacy_profile_execution(
        host: str,
        port: int,
        db_name: str,
        username: str,
        password: str,
        schema_data: dict,
    ) -> dict:
        """Legacy profiling logic preserved for future opt-in/approval implementation."""
        db_url = f"postgresql+asyncpg://{username}:{password}@{host}:{port}/{db_name}"
        engine = create_async_engine(db_url)
        profiling_data = {}

        try:
            async with engine.connect() as conn:
                for table_name, table_info in schema_data.items():
                    profiling_data[table_name] = {}
                    for col in table_info["columns"]:
                        col_name = col["name"]
                        col_type = col["type"].lower()

                        if (
                            any(
                                t in col_type
                                for t in ["text", "bytea", "uuid", "json", "binary"]
                            )
                            or col_name.endswith("_id")
                            or col_name == "id"
                        ):
                            continue

                        try:
                            stmt_count = select(
                                func.count(func.distinct(column(col_name)))
                            ).select_from(table(table_name))
                            count_res = await conn.execute(stmt_count)
                            distinct_count = count_res.scalar() or 0

                            if 0 < distinct_count <= 15:
                                stmt_values = (
                                    select(func.distinct(column(col_name)))
                                    .select_from(table(table_name))
                                    .limit(15)
                                )
                                val_res = await conn.execute(stmt_values)
                                vals = [
                                    row[0]
                                    for row in val_res.fetchall()
                                    if row[0] is not None
                                ]
                                profiling_data[table_name][col_name] = [
                                    str(v) for v in vals
                                ]
                        except Exception as col_err:
                            LOGGER.warning(
                                "Profiling failed for %s.%s: %s",
                                table_name,
                                col_name,
                                col_err,
                            )
        finally:
            await engine.dispose()

        return profiling_data
