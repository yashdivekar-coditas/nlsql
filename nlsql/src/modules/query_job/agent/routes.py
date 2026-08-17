from typing import Literal

from src.core.logger import LOGGER

from .state import AgentState


def route_after_intent(state: AgentState) -> Literal["generate", "fail"]:
    """Direct route depending on query security classifications."""
    if state.get("intent_classification") == "destructive":
        LOGGER.warning("Routing to fail due to destructive intent.")
        return "fail"
    return "generate"


def route_after_validation(state: AgentState) -> Literal["execute", "retry", "fail"]:
    """Decide where to route after validator checks."""
    if state["status"] == "failed":
        # Hard fail (e.g. destructive intent slipped through) — never retry
        return "fail"
    if state["status"] == "validation_failed":
        # SQL was rejected by the safety check — give the LLM a chance to fix it
        retry_count = state["retry_count"]
        if retry_count < 3:
            return "retry"
        return "fail"
    return "execute"


def route_after_approval(state: AgentState) -> Literal["execute", "fail"]:
    """Decide route based on human operator approval."""
    if state["status"] == "rejected":
        return "fail"
    return "execute"


def route_after_execution(state: AgentState) -> Literal["retry", "summarize", "fail"]:
    """Evaluate execution results. Retry on SQL errors. Empty rows are summarized as 'no results found'."""
    result = state["execution_result"] or {}
    has_error = result.get("error") is not None

    if not has_error:
        # Both empty and non-empty result sets are valid — let the summarizer explain them
        return "summarize"

    retry_count = state["retry_count"]
    if retry_count < 3:
        return "retry"
    return "fail"
