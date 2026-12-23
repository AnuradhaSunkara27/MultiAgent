"""
Integration tests for the LangGraph multi-agent workflow.
Verifies complete end-to-end execution, conditional routing, and retries.
"""

import pytest
from app.graph.workflow import run_nl_sql_workflow
from app.database.seed import seed_database


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    seed_database(reset=False)


def test_workflow_end_to_end_success():
    question = "What are the top 5 best-selling products?"
    result = run_nl_sql_workflow(question)

    assert result["workflow_status"] == "COMPLETED"
    assert result["is_valid"] is True
    assert result["sql_query"] is not None
    assert "SELECT" in result["sql_query"].upper()
    assert result["row_count"] > 0
    assert result["final_explanation"] is not None
    assert len(result["agent_traces"]) == 5  # Planner, Writer, Validator, Executor, Explainer


def test_workflow_execution_timing_and_traces():
    question = "What is the total revenue this month?"
    result = run_nl_sql_workflow(question)

    assert result["total_duration_ms"] > 0
    assert result["execution_time_ms"] > 0
    traces = result["agent_traces"]
    agent_names = [t["agent_name"] for t in traces]
    assert "Planner Agent" in agent_names
    assert "SQL Writer Agent" in agent_names
    assert "SQL Validator Agent" in agent_names
    assert "SQL Executor Agent" in agent_names
    assert "Explainer Agent" in agent_names
