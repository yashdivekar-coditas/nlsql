from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from .nodes import (
    graceful_failure_node,
    human_approval_node,
    result_summarizer_node,
    retry_bookkeeper_node,
    schema_retriever_node,
    sql_executor_node,
    sql_generator_node,
    sql_validator_node,
)
from .routes import (
    route_after_approval,
    route_after_execution,
    route_after_intent,
    route_after_validation,
)
from .safety import intent_classifier_node
from .state import AgentState

workflow = StateGraph(AgentState)

# Mount nodes
workflow.add_node("intent_classifier", intent_classifier_node)
workflow.add_node("schema_retriever", schema_retriever_node)
workflow.add_node("sql_generator", sql_generator_node)
workflow.add_node("sql_validator", sql_validator_node)
workflow.add_node("human_approval", human_approval_node)
workflow.add_node("sql_executor", sql_executor_node)
workflow.add_node("result_summarizer", result_summarizer_node)
workflow.add_node("graceful_failure", graceful_failure_node)
workflow.add_node("retry_bookkeeper", retry_bookkeeper_node)

# Set entry point
workflow.set_entry_point("intent_classifier")

# Intent routing
workflow.add_conditional_edges(
    "intent_classifier",
    route_after_intent,
    {"generate": "schema_retriever", "fail": "graceful_failure"},
)

# Main path
workflow.add_edge("schema_retriever", "sql_generator")
workflow.add_edge("sql_generator", "sql_validator")

# Validation routing — validation_failed goes to retry; hard failures go straight to fail
workflow.add_conditional_edges(
    "sql_validator",
    route_after_validation,
    {
        "execute": "sql_executor",
        "retry": "retry_bookkeeper",
        "fail": "graceful_failure",
    },
)

# Human approval path routing
workflow.add_conditional_edges(
    "human_approval",
    route_after_approval,
    {"execute": "sql_executor", "fail": "graceful_failure"},
)

# Execution routing (with safe retry path through bookkeeping)
workflow.add_conditional_edges(
    "sql_executor",
    route_after_execution,
    {
        "retry": "retry_bookkeeper",
        "summarize": "result_summarizer",
        "fail": "graceful_failure",
    },
)

workflow.add_edge("retry_bookkeeper", "sql_generator")
workflow.add_edge("result_summarizer", END)
workflow.add_edge("graceful_failure", END)

checkpointer = MemorySaver()
query_agent_graph = workflow.compile(
    checkpointer=checkpointer, interrupt_before=["human_approval"]
)
