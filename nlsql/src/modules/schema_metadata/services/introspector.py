from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

COLUMNS_QUERY = """
    SELECT 
        c.table_name,
        c.column_name,
        c.data_type,
        c.is_nullable,
        c.column_default,
        pd.description AS column_description
    FROM 
        information_schema.columns c
    LEFT JOIN pg_catalog.pg_statio_all_tables st 
        ON c.table_schema = st.schemaname AND c.table_name = st.relname
    LEFT JOIN pg_catalog.pg_description pd 
        ON pd.objoid = st.relid AND pd.objsubid = c.ordinal_position
    WHERE 
        c.table_schema = 'public'
    ORDER BY 
        c.table_name, c.ordinal_position;
"""

PK_QUERY = """
    SELECT 
        tc.table_name,
        kcu.column_name
    FROM 
        information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu 
            ON tc.constraint_name = kcu.constraint_name
            AND tc.table_schema = kcu.table_schema
    WHERE 
        tc.constraint_type = 'PRIMARY KEY' 
        AND tc.table_schema = 'public'
    ORDER BY 
        tc.table_name, kcu.ordinal_position;
"""

FK_QUERY = """
    SELECT
        tc.table_name          AS from_table,
        a1.attname             AS from_column,
        c2.relname             AS to_table,
        a2.attname             AS to_column
    FROM
        information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
            ON tc.constraint_name = kcu.constraint_name
            AND tc.table_schema   = kcu.table_schema
        JOIN pg_catalog.pg_constraint const
            ON const.conname = tc.constraint_name
        JOIN pg_catalog.pg_class     c1 ON c1.oid = const.conrelid
        JOIN pg_catalog.pg_class     c2 ON c2.oid = const.confrelid
        JOIN pg_catalog.pg_attribute a1
            ON a1.attrelid = c1.oid AND a1.attnum = ANY(const.conkey)
        JOIN pg_catalog.pg_attribute a2
            ON a2.attrelid = c2.oid AND a2.attnum = ANY(const.confkey)
    WHERE
        tc.constraint_type = 'FOREIGN KEY'
        AND tc.table_schema = 'public'
        AND a1.attname = kcu.column_name;
"""


class SchemaIntrospector:
    @staticmethod
    async def introspect(
        host: str, port: int, db_name: str, username: str, password: str
    ) -> dict:
        db_url = f"postgresql+asyncpg://{username}:{password}@{host}:{port}/{db_name}"
        engine = create_async_engine(db_url)

        try:
            async with engine.connect() as conn:
                cols_res = await conn.execute(text(COLUMNS_QUERY))
                pks_res = await conn.execute(text(PK_QUERY))
                fks_res = await conn.execute(text(FK_QUERY))

                schema_data = {}

                # Map column definitions
                for row in cols_res.mappings():
                    t_name = row["table_name"]
                    if t_name not in schema_data:
                        schema_data[t_name] = {
                            "columns": [],
                            "primary_key": [],
                            "foreign_keys": [],
                        }

                    schema_data[t_name]["columns"].append(
                        {
                            "name": row["column_name"],
                            "type": row["data_type"],
                            "nullable": row["is_nullable"] == "YES",
                            "default": str(row["column_default"])
                            if row["column_default"] is not None
                            else None,
                            "description": row["column_description"],
                        }
                    )

                # Map primary keys
                for row in pks_res.mappings():
                    t_name = row["table_name"]
                    if t_name in schema_data:
                        schema_data[t_name]["primary_key"].append(row["column_name"])

                # Map foreign keys
                for row in fks_res.mappings():
                    t_name = row["from_table"]
                    if t_name in schema_data:
                        existing = schema_data[t_name]["foreign_keys"]
                        new_fk = {
                            "constrained_columns": [row["from_column"]],
                            "referred_table": row["to_table"],
                            "referred_columns": [row["to_column"]],
                        }
                        if new_fk not in existing:
                            existing.append(new_fk)

                return schema_data
        finally:
            await engine.dispose()
