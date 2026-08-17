import sqlglot
from langchain_core.messages import HumanMessage, SystemMessage
from sqlglot import exp

from src.core.logger import LOGGER

from .llm_resolver import resolve_llm
from .prompts import INTENT_CLASSIFIER_SYSTEM
from .state import AgentState


def is_safe_select_query(sql: str) -> tuple[bool, str]:
    """Rigorous SQL safety checks using sqlglot and keyword matching.

    Returns:
        (is_safe, reason) — reason is empty string when safe.
    """
    try:
        parsed = sqlglot.parse_one(sql, read="postgres")
        if not isinstance(parsed, exp.Select):
            return (
                False,
                f"Statement is not a SELECT query (got {type(parsed).__name__}).",
            )

        for node in parsed.walk():
            if isinstance(
                node,
                (
                    exp.Insert,
                    exp.Update,
                    exp.Delete,
                    exp.Drop,
                    exp.Alter,
                    exp.Create,
                    exp.Command,
                    exp.TruncateTable,
                ),
            ):
                return (
                    False,
                    f"Disallowed statement type '{type(node).__name__}' detected inside query.",
                )

        forbidden_keywords = [
            "insert ",
            "update ",
            "delete ",
            "drop ",
            "alter ",
            "create ",
            "truncate ",
            "grant ",
            "revoke ",
            "replace ",
            "copy ",
        ]
        sql_lower = sql.lower()
        for keyword in forbidden_keywords:
            if keyword in sql_lower:
                return (
                    False,
                    f"Forbidden keyword '{keyword.strip()}' found in SQL text.",
                )

        return True, ""
    except Exception as exc:
        LOGGER.warning(
            "sqlglot failed to parse SQL (treating as unsafe): %s | SQL: %s", exc, sql
        )
        return False, f"SQL could not be parsed: {exc}"


async def intent_classifier_node(state: AgentState) -> dict:
    """Verify that user's natural language question is readonly query intent."""
    LOGGER.info("Agent [intent_classifier]: Checking question safety intent.")

    # We use validator LLM configuration as security guardrail
    llm = await resolve_llm("sql_validator", state)
    messages = [
        SystemMessage(content=INTENT_CLASSIFIER_SYSTEM),
        HumanMessage(content=state["original_question"]),
    ]
    try:
        response = await llm.ainvoke(messages)
        intent = response.content.strip().lower()
        if "destructive" in intent:
            return {"intent_classification": "destructive", "status": "failed"}
        return {"intent_classification": "readonly"}
    except Exception as exc:
        LOGGER.error("Intent classification failed, defaulting to destructive: %s", exc)
        return {"intent_classification": "destructive", "status": "failed"}
