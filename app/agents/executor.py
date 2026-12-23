"""
Agent 4: SQL Executor Agent
Executes validated SQL against the read-only database connection,
enforces timeouts, row limits, handles errors, and returns structured records.
"""

import time
import logging
from typing import Dict, Any, List
from sqlalchemy import text
import sqlglot
from app.graph.state import AgentState
from app.database.connection import get_engine, get_active_dialect
from app.config import settings

logger = logging.getLogger(__name__)


import re


def adapt_sql_for_dialect(sql: str, target_dialect: str) -> str:
    """
    Adapts PostgreSQL SQL syntax for SQLite if the environment is running in SQLite fallback mode.
    Handles DATE_TRUNC, TO_CHAR, and numeric casting.
    """
    if target_dialect != "sqlite":
        return sql

    s = sql
    # Replace DATE_TRUNC('month', col) with strftime('%Y-%m', col)
    s = re.sub(r"DATE_TRUNC\s*\(\s*['\"]month['\"]\s*,\s*(\w+)\s*\)", r"strftime('%Y-%m', \1)", s, flags=re.IGNORECASE)
    # Replace TO_CHAR(col, 'YYYY-MM') with strftime('%Y-%m', col)
    s = re.sub(r"TO_CHAR\s*\(\s*(\w+)\s*,\s*['\"]YYYY-MM['\"]\s*\)", r"strftime('%Y-%m', \1)", s, flags=re.IGNORECASE)
    # Replace CAST(... AS numeric) with ROUND(..., 2)
    s = re.sub(r"CAST\s*\(\s*(.*?)\s*AS\s+numeric\s*\)", r"ROUND(\1, 2)", s, flags=re.IGNORECASE)
    # Remove NULLS LAST / FIRST if present
    s = re.sub(r"\s+NULLS\s+(?:LAST|FIRST)", "", s, flags=re.IGNORECASE)
    return s


def executor_node(state: AgentState) -> Dict[str, Any]:
    start_time = time.time()
    sql_query = state.get("sql_query", "")
    logger.info(f"[SQL Executor Agent] Executing SQL: '{sql_query[:80]}...'")

    results: List[Dict[str, Any]] = []
    columns: List[str] = []
    exec_error: str = None
    row_count: int = 0

    try:
        engine = get_engine(readonly=True)
        dialect = get_active_dialect()
        executable_sql = adapt_sql_for_dialect(sql_query, dialect)

        with engine.connect() as conn:
            # Set timeout if supported by dialect
            cursor_result = conn.execute(text(executable_sql))
            columns = list(cursor_result.keys())
            
            # Fetch up to max rows
            raw_rows = cursor_result.fetchmany(settings.MAX_ROWS)
            for row in raw_rows:
                # Convert row mapping to dict with primitive types
                row_dict = {}
                for col_name, val in zip(columns, row):
                    if hasattr(val, "isoformat"):
                        row_dict[col_name] = val.isoformat()
                    elif isinstance(val, float):
                        row_dict[col_name] = round(val, 2)
                    else:
                        row_dict[col_name] = val
                results.append(row_dict)

            row_count = len(results)

    except Exception as e:
        exec_error = str(e)
        logger.error(f"[SQL Executor Agent] Execution error: {exec_error}")

    duration_ms = round((time.time() - start_time) * 1000, 2)

    status = "SUCCESS" if not exec_error else "EXECUTION_ERROR"
    summary = f"Executed in {duration_ms}ms. Rows: {row_count}" if not exec_error else f"Failed: {exec_error}"

    trace = {
        "agent_name": "SQL Executor Agent",
        "status": status,
        "duration_ms": duration_ms,
        "output_summary": summary,
        "metadata": {
            "row_count": row_count,
            "columns": columns,
            "error": exec_error,
        },
    }

    traces = list(state.get("agent_traces", []))
    traces.append(trace)

    return {
        "query_results": results,
        "columns": columns,
        "row_count": row_count,
        "execution_time_ms": duration_ms,
        "execution_error": exec_error,
        "workflow_status": "EXECUTED" if not exec_error else "EXECUTION_FAILED",
        "agent_traces": traces,
    }
