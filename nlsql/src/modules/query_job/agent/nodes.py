import json
from typing import Any
from uuid import UUID

from src.core.logger import LOGGER
from src.modules.connection.services.connection import ConnectionService
from src.modules.schema_metadata.repositories.schema_metadata import (
    SchemaMetadataRepository,
)

from .llm_resolver import resolve_llm
from .prompts import RESULT_SUMMARIZER_HUMAN, SQL_GENERATOR_HUMAN, SQL_GENERATOR_SYSTEM
from .safety import is_safe_select_query
from .state import AgentState


async def schema_retriever_node(state: AgentState) -> dict[str, Any]:
    """Retrieve database schema structures and enrichment descriptions from SchemaMetadataRepository."""
    LOGGER.info("Graph [schema_retriever]: Fetching schema metadata.")
    connection_id = UUID(state["connection_id"])

    repo = SchemaMetadataRepository()
    metadata = await repo.get_by_connection_or_none(connection_id)
    if not metadata:
        return {"schema_context": "Database schema context is empty or unavailable."}

    schema_parts = []
    tables = metadata.tables_json
    enrichment = metadata.enrichment_json or {}
    profiling = metadata.profiling_json or {}
    relations = metadata.relationship_graph_json or {}

    for table_name, table_info in tables.items():
        table_desc = enrichment.get(table_name, {}).get(
            "description", "No description available."
        )
        schema_parts.append(f"### Table: {table_name}")
        schema_parts.append(f"Description: {table_desc}")
        schema_parts.append("Columns:")

        for col in table_info["columns"]:
            col_name = col["name"]
            col_type = col["type"]
            col_desc = (
                enrichment.get(table_name, {})
                .get("columns", {})
                .get(col_name, "No field description.")
            )

            profile_vals = profiling.get(table_name, {}).get(col_name)
            profile_str = (
                f" [Sample values: {', '.join(profile_vals)}]" if profile_vals else ""
            )
            schema_parts.append(f"  - {col_name} ({col_type}): {col_desc}{profile_str}")

        table_relations = relations.get(table_name, [])
        if table_relations:
            schema_parts.append("Foreign Key Joins:")
            for rel in table_relations:
                schema_parts.append(
                    f"  - {rel['from_columns']} -> {rel['to_table']}({rel['to_columns']})"
                )

        schema_parts.append("\n")

    schema_context = "\n".join(schema_parts)
    return {"schema_context": schema_context}


async def sql_generator_node(state: AgentState) -> dict[str, Any]:
    """Invoke the LLM to generate a target SQL query."""
    LOGGER.info("Graph [sql_generator]: Generating query.")
    llm = await resolve_llm("sql_generator", state)

    retry_str = ""
    if state["query_history"]:
        failed_attempts = []
        for i, attempt in enumerate(state["query_history"]):
            failed_attempts.append(
                f"Attempt {i + 1}:\n"
                f"Generated SQL: {attempt['sql']}\n"
                f"Execution Output/Error: {attempt['error']}\n"
            )
        verbosity = state["config_overrides"].get("retry_context_verbosity", "full")
        if verbosity == "full":
            retry_str = (
                "\nYour previous SQL query attempts failed. Use this feedback to correct the query:\n"
                + "\n".join(failed_attempts)
            )
        else:
            retry_str = f"\nYour last SQL query attempt failed with error: '{state['query_history'][-1]['error']}'. Please fix the SQL syntax or logical joins."

    history_str = ""
    if state["conversation_history"]:
        history_turns = [
            f"User: {turn['question']}\nAgent Summary: {turn['answer_summary']}"
            for turn in state["conversation_history"]
        ]
        history_str = "\nPrior conversation history:\n" + "\n".join(history_turns)

    human_msg = SQL_GENERATOR_HUMAN.format(
        schema_context=state["schema_context"],
        history_str=history_str,
        retry_str=retry_str,
        question=state["original_question"],
    )

    from langchain_core.messages import HumanMessage, SystemMessage

    messages = [
        SystemMessage(content=SQL_GENERATOR_SYSTEM),
        HumanMessage(content=human_msg),
    ]
    response = await llm.ainvoke(messages)
    sql_text = response.content.strip()

    if sql_text.startswith("```"):
        lines = sql_text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines[-1].startswith("```"):
            lines = lines[:-1]
        sql_text = "\n".join(lines).strip()

    return {"generated_sql": sql_text}


async def sql_validator_node(state: AgentState) -> dict[str, Any]:
    """Perform security and syntactic checks on generated SQL."""
    LOGGER.info("Graph [sql_validator]: Validating query safety.")
    sql = state["generated_sql"]
    if not sql:
        return {
            "status": "failed",
            "execution_result": {"error": "SQL generation returned empty text."},
        }

    is_safe, reason = is_safe_select_query(sql)
    if not is_safe:
        LOGGER.warning("Safety violation in generated SQL (%s): %s", reason, sql)
        return {
            # Use a distinct status so route_after_validation can send this to retry
            # rather than immediately failing. The LLM will see the reason and fix it.
            "status": "validation_failed",
            "execution_result": {"error": f"SQL safety check failed: {reason}"},
        }
    return {"status": "pending"}


async def human_approval_node(state: AgentState) -> dict[str, Any]:
    """Interrupt boundary node. Awaiting user approval."""
    LOGGER.info("Graph [human_approval]: Suspended. Awaiting user approval.")
    return {}


async def sql_executor_node(state: AgentState) -> dict[str, Any]:
    """Execute the query against the target database."""
    LOGGER.info("Graph [sql_executor]: Running SQL query.")
    connection_id = UUID(state["connection_id"])
    sql = state["generated_sql"]
    query_id = UUID(state["session_id"])

    conn_svc = ConnectionService()
    result = await conn_svc.execute_query(connection_id, sql, query_id)
    return {"execution_result": result}


async def result_summarizer_node(state: AgentState) -> dict[str, Any]:
    """Invoke the LLM to format query rows into a natural language response."""
    LOGGER.info("Graph [result_summarizer]: Summarizing rows.")
    llm = await resolve_llm("summarizer", state)
    result = state["execution_result"] or {}
    rows = result.get("rows", [])

    human_msg = RESULT_SUMMARIZER_HUMAN.format(
        question=state["original_question"],
        sql=state["generated_sql"],
        rows=json.dumps(
            rows, default=str
        ),  # default=str handles UUID, datetime, Decimal etc.
    )

    from langchain_core.messages import HumanMessage

    response = await llm.ainvoke([HumanMessage(content=human_msg)])
    return {"final_answer": response.content.strip(), "status": "success"}


async def graceful_failure_node(state: AgentState) -> dict[str, Any]:
    """Set final answer details for failures."""
    LOGGER.info("Graph [graceful_failure]: Query pipeline failed.")
    error_msg = "Unknown error"
    if state["execution_result"] and state["execution_result"].get("error"):
        error_msg = state["execution_result"]["error"]
    elif state["status"] == "rejected":
        error_msg = "Query execution was rejected by a human operator."
    elif state["intent_classification"] == "destructive":
        error_msg = "Destructive DB operations are blocked by intent safety policies."

    final_answer = (
        f"Sorry, I was unable to retrieve a valid answer. Reason: {error_msg}"
    )
    return {"final_answer": final_answer, "status": "failed"}


async def retry_bookkeeper_node(state: AgentState) -> dict[str, Any]:
    """Safely increments the retry counter and saves failed query history."""
    LOGGER.info(
        "Graph [retry_bookkeeper]: Registering attempt %d fail.",
        state["retry_count"] + 1,
    )
    result = state["execution_result"] or {}
    history = list(state["query_history"])
    history.append(
        {
            "sql": state["generated_sql"],
            "error": result.get("error") or "Empty result rows returned.",
        }
    )
    # Cap query history to the last 3 entries
    history = history[-3:]
    return {"query_history": history, "retry_count": state["retry_count"] + 1}
