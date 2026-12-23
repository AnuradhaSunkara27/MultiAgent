from typing import TypedDict, Optional, List, Dict, Any


class AgentTrace(TypedDict):
    agent_name: str
    status: str
    duration_ms: float
    output_summary: str
    metadata: Dict[str, Any]


class AgentState(TypedDict):
    question: str
    plan: Optional[Dict[str, Any]]
    relevant_tables: List[str]
    schema_context: str
    sql_query: Optional[str]
    sql_explanation: Optional[str]
    is_valid: bool
    validation_error: Optional[str]
    retry_count: int
    query_results: Optional[List[Dict[str, Any]]]
    columns: Optional[List[str]]
    row_count: int
    execution_time_ms: float
    execution_error: Optional[str]
    final_explanation: Optional[str]
    workflow_status: str
    agent_traces: List[Dict[str, Any]]
