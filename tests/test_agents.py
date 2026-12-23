"""
Unit tests for the 5 Specialized Agents.
"""

import pytest
from app.agents.planner import planner_node
from app.agents.sql_writer import sql_writer_node
from app.agents.validator import validator_node
from app.agents.executor import executor_node
from app.agents.explainer import explainer_node
from app.services.schema_retriever import get_relevant_schema, analyze_intent_tables
from app.database.seed import seed_database


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    seed_database(reset=False)


def test_schema_retriever_selects_relevant_tables_only():
    q = "What are the top 5 best-selling products?"
    tables, schema_context = get_relevant_schema(q)
    assert "products" in tables
    assert "order_items" in tables
    assert "reviews" not in tables
    assert "CREATE TABLE products" in schema_context
    assert "CREATE TABLE reviews" not in schema_context


def test_planner_agent():
    state = {
        "question": "What are the top 5 best-selling products?",
        "agent_traces": [],
    }
    out = planner_node(state)
    assert "plan" in out
    assert "relevant_tables" in out
    assert out["workflow_status"] == "PLANNED"
    assert len(out["agent_traces"]) == 1


def test_sql_writer_agent():
    state = {
        "question": "What are the top 5 best-selling products?",
        "plan": {"tables": ["products", "order_items"], "limit": 5},
        "schema_context": "CREATE TABLE products ...",
        "agent_traces": [],
    }
    out = sql_writer_node(state)
    assert "sql_query" in out
    assert "SELECT" in out["sql_query"].upper()
    assert out["workflow_status"] == "GENERATED"


def test_validator_agent():
    valid_state = {
        "sql_query": "SELECT product_name, price FROM products LIMIT 5;",
        "agent_traces": [],
    }
    out_valid = validator_node(valid_state)
    assert out_valid["is_valid"] is True
    assert out_valid["workflow_status"] == "VALIDATED"

    invalid_state = {
        "sql_query": "DROP TABLE products;",
        "agent_traces": [],
    }
    out_invalid = validator_node(invalid_state)
    assert out_invalid["is_valid"] is False
    assert out_invalid["retry_count"] == 1
    assert out_invalid["workflow_status"] == "VALIDATION_FAILED"


def test_executor_agent():
    state = {
        "sql_query": "SELECT product_name, price FROM products ORDER BY price DESC LIMIT 5;",
        "agent_traces": [],
    }
    out = executor_node(state)
    assert out["execution_error"] is None
    assert out["row_count"] == 5
    assert len(out["query_results"]) == 5
    assert "product_name" in out["columns"]
    assert out["workflow_status"] == "EXECUTED"


def test_explainer_agent():
    state = {
        "question": "What are the top 5 best-selling products?",
        "sql_query": "SELECT product_name FROM products LIMIT 5;",
        "query_results": [{"product_name": "Noise-Canceling Wireless Headphones", "total_units_sold": 150}],
        "row_count": 1,
        "is_valid": True,
        "agent_traces": [],
    }
    out = explainer_node(state)
    assert out["final_explanation"] is not None
    assert len(out["final_explanation"]) > 20
    assert out["workflow_status"] == "COMPLETED"
