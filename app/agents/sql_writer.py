"""
Agent 2: SQL Writer Agent
Generates PostgreSQL-compatible SQL using the structured plan and schema-aware context.
Incorporates validator and execution feedback on retry cycles.
"""

import time
import json
import logging
from typing import Dict, Any
from app.graph.state import AgentState
from app.services.llm_service import invoke_llm

logger = logging.getLogger(__name__)

SQL_WRITER_SYSTEM_PROMPT = """You are an expert Senior PostgreSQL Database Engineer.
Your task is to write high-performance, strictly valid, read-only SELECT SQL queries
based on a structured Query Plan and the provided schema context.

Rules:
1. ONLY generate a single SELECT statement. Never generate INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, or CREATE.
2. Only reference tables and columns present in the provided schema.
3. Use explicit JOIN syntax with explicit table aliases (e.g. products p JOIN order_items oi ON p.product_id = oi.product_id).
4. For monetary values and divisions, cast to NUMERIC and ROUND to 2 decimal places: ROUND(CAST(val AS numeric), 2).
5. Always apply an appropriate LIMIT (max 100).
6. Never include comments within quotes or multi-statement delimiters.
7. Return clean SQL inside ```sql code blocks or bare SQL.
"""


def sql_writer_node(state: AgentState) -> Dict[str, Any]:
    start_time = time.time()
    question = state["question"]
    plan = state.get("plan", {})
    schema_context = state.get("schema_context", "")
    validation_error = state.get("validation_error")
    previous_sql = state.get("sql_query")
    retry_count = state.get("retry_count", 0)

    logger.info(f"[SQL Writer Agent] Generating SQL for question: '{question}' (Attempt {retry_count + 1})")

    # Construct prompt with feedback if this is a retry
    retry_guidance = ""
    if validation_error:
        retry_guidance = f"""
PREVIOUS SQL ATTEMPT:
{previous_sql}

VALIDATION / REJECTION ERROR:
{validation_error}

CRITICAL: Fix the above error immediately. Ensure strict compliance with PostgreSQL syntax and schema whitelist.
"""

    prompt = f"""User Question: "{question}"

Structured Query Plan:
{json.dumps(plan, indent=2)}

Relevant Schema Context:
{schema_context}
{retry_guidance}
Generate the PostgreSQL SELECT query for this analytical request."""

    raw_response = invoke_llm(prompt, system_prompt=SQL_WRITER_SYSTEM_PROMPT, temperature=0.0)

    # Clean SQL output
    sql = raw_response.strip()
    if "```sql" in sql:
        sql = sql.split("```sql")[1].split("```")[0].strip()
    elif "```" in sql:
        sql = sql.split("```")[1].split("```")[0].strip()

    duration_ms = round((time.time() - start_time) * 1000, 2)
    trace = {
        "agent_name": "SQL Writer Agent",
        "status": "SUCCESS",
        "duration_ms": duration_ms,
        "output_summary": f"Generated SQL query (attempt {retry_count + 1}). Length: {len(sql)} chars",
        "metadata": {
            "retry_count": retry_count,
            "has_error_feedback": bool(validation_error),
            "sql_preview": sql[:120] + "..." if len(sql) > 120 else sql,
        },
    }

    traces = list(state.get("agent_traces", []))
    traces.append(trace)

    return {
        "sql_query": sql,
        "sql_explanation": f"Generated SQL query targeting tables: {plan.get('tables', [])}",
        "workflow_status": "GENERATED",
        "agent_traces": traces,
    }
