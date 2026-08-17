from typing import Any, TypedDict


class AgentState(TypedDict):
    session_id: str
    connection_id: str
    original_question: str
    conversation_history: list[dict[str, str]]
    schema_context: str
    generated_sql: str | None
    query_history: list[dict[str, Any]]
    retry_count: int
    execution_result: dict[str, Any] | None
    final_answer: str | None
    status: str  # "pending" | "success" | "failed" | "awaiting_approval" | "rejected"
    config_overrides: dict[str, Any]
    intent_classification: str | None  # "readonly" | "destructive"
