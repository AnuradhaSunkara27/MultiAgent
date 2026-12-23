"""
LangGraph Multi-Agent Orchestration Workflow.
Coordinates:
START -> Planner -> SQL Writer -> SQL Validator -> [Conditional: Retry / Execute] -> Explainer -> END
"""

import time
import os
import logging
from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, START, END
from app.graph.state import AgentState
from app.agents.planner import planner_node
from app.agents.sql_writer import sql_writer_node
from app.agents.validator import validator_node
from app.agents.executor import executor_node
from app.agents.explainer import explainer_node
from app.config import settings

logger = logging.getLogger(__name__)

# Configure LangSmith environment if keys exist
if settings.LANGCHAIN_TRACING_V2.lower() == "true" and settings.LANGCHAIN_API_KEY:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.LANGCHAIN_API_KEY
    os.environ["LANGCHAIN_PROJECT"] = settings.LANGCHAIN_PROJECT
    os.environ["LANGCHAIN_ENDPOINT"] = settings.LANGCHAIN_ENDPOINT
    logger.info(f"LangSmith Tracing ENABLED for project: {settings.LANGCHAIN_PROJECT}")
else:
    os.environ["LANGCHAIN_TRACING_V2"] = "false"


def route_after_validation(state: AgentState) -> Literal["sql_executor", "sql_writer", "explainer"]:
    """
    Conditional routing edge after validation.
    - If valid -> Proceed to sql_executor
    - If invalid and attempts < MAX_RETRIES -> Loop back to sql_writer
    - If invalid and attempts >= MAX_RETRIES -> Route directly to explainer with diagnostic
    """
    is_valid = state.get("is_valid", False)
    retry_count = state.get("retry_count", 0)
    max_retries = settings.MAX_RETRIES

    if is_valid:
        logger.info("[Workflow Router] Validation passed -> routing to SQL Executor.")
        return "sql_executor"
    elif retry_count < max_retries:
        logger.warning(f"[Workflow Router] Validation failed (Attempt {retry_count}/{max_retries}) -> routing back to SQL Writer.")
        return "sql_writer"
    else:
        logger.error(f"[Workflow Router] Validation failed after {max_retries} attempts -> routing to Explainer with diagnostic.")
        return "explainer"


def build_graph():
    """
    Constructs and compiles the multi-agent LangGraph workflow.
    """
    builder = StateGraph(AgentState)

    # Register nodes
    builder.add_node("planner", planner_node)
    builder.add_node("sql_writer", sql_writer_node)
    builder.add_node("sql_validator", validator_node)
    builder.add_node("sql_executor", executor_node)
    builder.add_node("explainer", explainer_node)

    # Graph edges
    builder.add_edge(START, "planner")
    builder.add_edge("planner", "sql_writer")
    builder.add_edge("sql_writer", "sql_validator")

    # Conditional routing from validator
    builder.add_conditional_edges(
        "sql_validator",
        route_after_validation,
        {
            "sql_executor": "sql_executor",
            "sql_writer": "sql_writer",
            "explainer": "explainer",
        },
    )

    # From executor to explainer
    builder.add_edge("sql_executor", "explainer")

    # From explainer to END
    builder.add_edge("explainer", END)

    return builder.compile()


# Compile reusable workflow instance
workflow_app = build_graph()


def run_nl_sql_workflow(question: str) -> Dict[str, Any]:
    """
    High-level entrypoint to execute the multi-agent workflow for a natural language question.
    """
    start_total = time.time()
    initial_state: AgentState = {
        "question": question,
        "plan": None,
        "relevant_tables": [],
        "schema_context": "",
        "sql_query": None,
        "sql_explanation": None,
        "is_valid": False,
        "validation_error": None,
        "retry_count": 0,
        "query_results": None,
        "columns": None,
        "row_count": 0,
        "execution_time_ms": 0.0,
        "execution_error": None,
        "final_explanation": None,
        "workflow_status": "STARTED",
        "agent_traces": [],
    }

    final_state = workflow_app.invoke(initial_state)
    total_duration_ms = round((time.time() - start_total) * 1000, 2)
    final_state["total_duration_ms"] = total_duration_ms

    return final_state
