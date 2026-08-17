import asyncio
import json

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.core.logger import LOGGER


class SchemaEnricher:
    @staticmethod
    async def enrich(
        schema_data: dict,
        profiling_data: dict,
        conn_provider: str | None = None,
        conn_api_key: str | None = None,
        model_name: str | None = None,
    ) -> dict:
        provider = conn_provider
        api_key = conn_api_key

        llm = None
        if provider:
            from src.core.llm_factory import instantiate_llm

            try:
                llm = instantiate_llm(provider, model_name, api_key)
            except Exception as e:
                LOGGER.error("Failed to instantiate LLM provider %s: %s", provider, e)

        if not llm:
            LOGGER.warning(
                "No LLM keys resolved. Using catalog defaults for schema enrichment."
            )
            enrichment = {}
            for table, info in schema_data.items():
                enrichment[table] = {
                    "description": f"Table storing {table} records.",
                    "columns": {
                        c["name"]: f"Field {c['name']} representing {c['name']}."
                        for c in info["columns"]
                    },
                }
            return enrichment

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    (
                        "You are a database semantic catalog builder. Given a database table schema structure and sample profiled values, output a JSON object containing semantic business descriptions for the table and each of its columns. "
                        "Format the output strictly as a JSON object of this shape: \n"
                        "{{\n"
                        '  "description": "Overall description of table purpose",\n'
                        '  "columns": {{\n'
                        '     "col_name": "Description of what this column represents in business terms"\n'
                        "  }}\n"
                        "}}\n"
                        "Keep descriptions concise and factual. Focus on the business meaning of the fields, not structural properties."
                    ),
                ),
                (
                    "human",
                    "Table: {table}\nColumns: {columns}\nForeign Keys: {fks}\nSample Profiling Values: {sample}",
                ),
            ]
        )

        parser = JsonOutputParser()
        chain = prompt | llm | parser

        sem = asyncio.Semaphore(5)

        async def safe_ainvoke(
            table_name: str, cols: str, fks: str, sample: dict
        ) -> dict:
            async with sem:
                return await chain.ainvoke(
                    {
                        "table": table_name,
                        "columns": cols,
                        "fks": fks,
                        "sample": json.dumps(sample),
                    }
                )

        table_names = list(schema_data.keys())
        tasks = []
        for table in table_names:
            columns_str = ", ".join(
                [f"{c['name']} ({c['type']})" for c in schema_data[table]["columns"]]
            )
            fks_str = ", ".join(
                [
                    f"{fk['constrained_columns']} -> {fk['referred_table']}({fk['referred_columns']})"
                    for fk in schema_data[table].get("foreign_keys", [])
                ]
            )
            sample_val = profiling_data.get(table, {})
            tasks.append(safe_ainvoke(table, columns_str, fks_str, sample_val))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        enrichment = {}
        for idx, table in enumerate(table_names):
            res = results[idx]
            if isinstance(res, Exception):
                LOGGER.error(
                    "LLM semantic enrichment failed for table %s: %s", table, res
                )
                info = schema_data[table]
                enrichment[table] = {
                    "description": f"Table storing {table} records.",
                    "columns": {
                        c["name"]: f"Field {c['name']} representing {c['name']}."
                        for c in info["columns"]
                    },
                }
            else:
                enrichment[table] = res

        return enrichment
