"""
Agent 3: SQL Validator Agent
Validates SQL syntax, security, read-only guarantees, table whitelist,
and enforces limits before any query touches the database engine.
"""

import time
import logging
from typing import Dict, Any
from app.graph.state import AgentState
from app.services.sql_security import validate_sql
from app.config import settings

logger = logging.getLogger(__name__)


def validator_node(state: AgentState) -> Dict[str, Any]:
    start_time = time.time()
    sql_query = state.get("sql_query", "")
    retry_count = state.get("retry_count", 0)

    logger.info(f"[SQL Validator Agent] Inspecting SQL query: '{sql_query[:80]}...'")

    # Run independent programmatic validation
    validation_result = validate_sql(sql_query, max_limit=settings.MAX_ROWS)
    is_valid = validation_result["is_valid"]
    error_msg = validation_result.get("error")
    sanitized_sql = validation_result.get("sanitized_sql", sql_query)

    duration_ms = round((time.time() - start_time) * 1000, 2)

    if not is_valid:
        new_retry_count = retry_count + 1
        logger.warning(f"[SQL Validator Agent] Validation FAILED (Retry #{new_retry_count}): {error_msg}")
        trace_status = "REJECTED"
        summary = f"SQL rejected: {error_msg}. Routing to retry #{new_retry_count}"
        workflow_status = "VALIDATION_FAILED"
    else:
        new_retry_count = retry_count
        logger.info("[SQL Validator Agent] SQL query passed all security and syntax validations.")
        trace_status = "PASSED"
        summary = f"SQL approved for execution. Tables used: {validation_result.get('tables_used')}"
        workflow_status = "VALIDATED"

    trace = {
        "agent_name": "SQL Validator Agent",
        "status": trace_status,
        "duration_ms": duration_ms,
        "output_summary": summary,
        "metadata": {
            "is_valid": is_valid,
            "error": error_msg,
            "retry_count": new_retry_count,
            "tables_used": validation_result.get("tables_used", []),
        },
    }

    traces = list(state.get("agent_traces", []))
    traces.append(trace)

    return {
        "is_valid": is_valid,
        "validation_error": error_msg if not is_valid else None,
        "sql_query": sanitized_sql if is_valid else sql_query,
        "retry_count": new_retry_count,
        "workflow_status": workflow_status,
        "agent_traces": traces,
    }
