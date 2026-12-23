import time
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query as FastQuery
from pydantic import BaseModel, Field
from app.graph.workflow import run_nl_sql_workflow
from app.database.schema import ECOMMERCE_TABLES, get_all_table_names
from app.database.connection import test_connection
from app.config import settings

router = APIRouter()

# In-memory query execution history & metrics store
QUERY_HISTORY: List[Dict[str, Any]] = []


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, description="Natural language analytics question", example="What are the top 5 best-selling products?")


class AgentTraceModel(BaseModel):
    agent_name: str
    status: str
    duration_ms: float
    output_summary: str
    metadata: Dict[str, Any] = {}


class QueryResponse(BaseModel):
    question: str
    sql_query: Optional[str] = None
    results: Optional[List[Dict[str, Any]]] = None
    columns: Optional[List[str]] = None
    row_count: int = 0
    explanation: Optional[str] = None
    execution_time_ms: float = 0.0
    total_duration_ms: float = 0.0
    workflow_status: str
    is_valid: bool = False
    retry_count: int = 0
    validation_error: Optional[str] = None
    execution_error: Optional[str] = None
    agent_traces: List[AgentTraceModel] = []


class HealthResponse(BaseModel):
    status: str
    database: Dict[str, Any]
    llm_provider: str
    bedrock_model: str
    langsmith_tracing: str
    environment: str


class SchemaResponse(BaseModel):
    tables: List[str]
    schema_details: Dict[str, Any]


class MetricsResponse(BaseModel):
    total_queries: int
    successful_queries: int
    failed_queries: int
    success_rate_percent: float
    avg_total_duration_ms: float
    avg_sql_execution_ms: float
    retry_rate_percent: float


@router.get("/health", response_model=HealthResponse)
def get_health():
    db_status = test_connection()
    return HealthResponse(
        status="healthy" if db_status.get("status") == "connected" else "degraded",
        database=db_status,
        llm_provider=settings.LLM_PROVIDER,
        bedrock_model=settings.BEDROCK_MODEL_ID,
        langsmith_tracing="enabled" if settings.LANGCHAIN_TRACING_V2.lower() == "true" else "disabled",
        environment=settings.ENVIRONMENT,
    )


@router.post("/query", response_model=QueryResponse)
def execute_nl_query(payload: QueryRequest):
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Query question cannot be empty.")

    try:
        state = run_nl_sql_workflow(question)

        response_data = QueryResponse(
            question=question,
            sql_query=state.get("sql_query"),
            results=state.get("query_results") or [],
            columns=state.get("columns") or [],
            row_count=state.get("row_count", 0),
            explanation=state.get("final_explanation"),
            execution_time_ms=state.get("execution_time_ms", 0.0),
            total_duration_ms=state.get("total_duration_ms", 0.0),
            workflow_status=state.get("workflow_status", "UNKNOWN"),
            is_valid=state.get("is_valid", False),
            retry_count=state.get("retry_count", 0),
            validation_error=state.get("validation_error"),
            execution_error=state.get("execution_error"),
            agent_traces=[AgentTraceModel(**t) for t in state.get("agent_traces", [])],
        )

        # Record in query history
        history_entry = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "question": question,
            "sql_query": state.get("sql_query"),
            "workflow_status": state.get("workflow_status"),
            "row_count": state.get("row_count", 0),
            "execution_time_ms": state.get("execution_time_ms", 0.0),
            "total_duration_ms": state.get("total_duration_ms", 0.0),
            "retry_count": state.get("retry_count", 0),
            "is_valid": state.get("is_valid", False),
        }
        QUERY_HISTORY.append(history_entry)

        return response_data

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Multi-agent workflow error: {str(e)}")


@router.get("/schema", response_model=SchemaResponse)
def get_schema():
    return SchemaResponse(
        tables=get_all_table_names(),
        schema_details=ECOMMERCE_TABLES,
    )


@router.get("/history")
def get_query_history(limit: int = FastQuery(50, ge=1, le=200)):
    # Return reverse chronological
    return QUERY_HISTORY[-limit:][::-1]


@router.get("/metrics", response_model=MetricsResponse)
def get_system_metrics():
    total = len(QUERY_HISTORY)
    if total == 0:
        return MetricsResponse(
            total_queries=0,
            successful_queries=0,
            failed_queries=0,
            success_rate_percent=100.0,
            avg_total_duration_ms=0.0,
            avg_sql_execution_ms=0.0,
            retry_rate_percent=0.0,
        )

    successful = sum(1 for q in QUERY_HISTORY if q.get("workflow_status") == "COMPLETED")
    failed = total - successful
    retries = sum(1 for q in QUERY_HISTORY if q.get("retry_count", 0) > 0)
    avg_total = sum(q.get("total_duration_ms", 0.0) for q in QUERY_HISTORY) / total
    avg_sql = sum(q.get("execution_time_ms", 0.0) for q in QUERY_HISTORY) / total

    return MetricsResponse(
        total_queries=total,
        successful_queries=successful,
        failed_queries=failed,
        success_rate_percent=round((successful / total) * 100, 2),
        avg_total_duration_ms=round(avg_total, 2),
        avg_sql_execution_ms=round(avg_sql, 2),
        retry_rate_percent=round((retries / total) * 100, 2),
    )
