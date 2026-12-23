"""
Agent 5: Explainer Agent
Interprets the executed SQL query and raw database results to provide clear,
actionable business insights in plain English, strictly grounded in the real data.
"""

import time
import json
import logging
from typing import Dict, Any
from app.graph.state import AgentState
from app.services.llm_service import invoke_llm

logger = logging.getLogger(__name__)

EXPLAINER_SYSTEM_PROMPT = """You are a Senior E-commerce Analytics Consultant and Business Intelligence Lead.
Your role is to translate complex SQL query results into actionable, executive-ready insights.

Strict Rules:
1. Ground every claim strictly in the provided query results. NEVER invent numbers, percentages, or entities not in the data.
2. If the results are empty (0 rows), state clearly: "No records were found matching your criteria" and suggest potential reasons (e.g. strict status filters, inactive dates).
3. If an execution or validation error occurred, explain the technical limitation politely and guide the user on how to rephrase.
4. Structure your response with:
   - **Executive Summary**: 1-2 sentence direct answer to the user's question.
   - **Key Metrics & Findings**: Bullet points highlighting top performers, totals, or trends.
   - **Actionable Business Takeaway**: A strategic suggestion based on these numbers.
5. Keep explanations professional, concise, and non-technical.
"""


def format_results_preview(results: list, max_rows: int = 10) -> str:
    """Formats up to max_rows of results for LLM context."""
    if not results:
        return "No rows returned (0 records)."
    preview = results[:max_rows]
    return json.dumps(preview, indent=2)


def explainer_node(state: AgentState) -> Dict[str, Any]:
    start_time = time.time()
    question = state["question"]
    sql_query = state.get("sql_query", "")
    query_results = state.get("query_results", [])
    row_count = state.get("row_count", 0)
    validation_error = state.get("validation_error")
    execution_error = state.get("execution_error")
    retry_count = state.get("retry_count", 0)

    logger.info(f"[Explainer Agent] Generating explanation for '{question}' (Rows: {row_count})")

    # If all validation retries failed
    if not state.get("is_valid", False) and validation_error:
        explanation = (
            f"### Query Validation Alert\n\n"
            f"We could not safely formulate an authorized SQL query for your question after {retry_count} attempts.\n\n"
            f"**Validation Diagnostic**: `{validation_error}`\n\n"
            f"*Guidance*: Please ensure your query requests standard e-commerce metrics (products, orders, customers, reviews, revenue) and avoids unsupported syntax."
        )
    elif execution_error:
        explanation = (
            f"### Query Execution Diagnostic\n\n"
            f"An error occurred while executing the generated query against the database engine:\n\n"
            f"**Database Error**: `{execution_error}`\n\n"
            f"*Guidance*: Please refine your question or ensure the database tables are seeded."
        )
    elif row_count == 0:
        explanation = (
            f"### Analysis Summary\n\n"
            f"No matching records were found in the database for your question: *\"{question}\"*.\n\n"
            f"- **Observation**: The query executed successfully, but returned 0 rows.\n"
            f"- **Possible Causes**: The selected status or criteria might not have any matching data in this timeframe.\n"
            f"- **Suggested Action**: Broaden your search criteria or check overall database metrics."
        )
    else:
        results_preview = format_results_preview(query_results)
        prompt = f"""User Question: "{question}"

Executed SQL Query:
{sql_query}

Database Query Results ({row_count} total rows returned):
{results_preview}

Provide a concise, executive-level business explanation of these findings following your instructions."""

        explanation = invoke_llm(prompt, system_prompt=EXPLAINER_SYSTEM_PROMPT, temperature=0.1)

    duration_ms = round((time.time() - start_time) * 1000, 2)
    trace = {
        "agent_name": "Explainer Agent",
        "status": "SUCCESS",
        "duration_ms": duration_ms,
        "output_summary": f"Explanation generated ({len(explanation)} chars)",
        "metadata": {
            "row_count": row_count,
            "has_error": bool(validation_error or execution_error),
        },
    }

    traces = list(state.get("agent_traces", []))
    traces.append(trace)

    return {
        "final_explanation": explanation,
        "workflow_status": "COMPLETED" if (state.get("is_valid", False) and not execution_error) else "FAILED",
        "agent_traces": traces,
    }
