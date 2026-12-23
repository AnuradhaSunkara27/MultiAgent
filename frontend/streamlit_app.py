"""
Multi-Agent Natural Language to SQL Analytics Dashboard
Streamlit interactive frontend for e-commerce data exploration.
"""

import sys
import os
import time
import json
import pandas as pd
import requests
import streamlit as st
import plotly.express as px

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.graph.workflow import run_nl_sql_workflow
from app.database.connection import test_connection
from app.database.schema import ECOMMERCE_TABLES
from app.config import settings

# Page configuration
st.set_page_config(
    page_title="Multi-Agent E-Commerce SQL Analytics",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E293B;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #64748B;
        margin-bottom: 1.5rem;
    }
    .agent-card {
        background-color: #F8FAFC;
        border-radius: 8px;
        padding: 12px 16px;
        border: 1px solid #E2E8F0;
        margin-bottom: 8px;
    }
    .metric-badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 12px;
        font-size: 0.82rem;
        font-weight: 600;
    }
    .badge-success { background-color: #DCFCE7; color: #166534; }
    .badge-warning { background-color: #FEF9C3; color: #854D0E; }
    .badge-danger { background-color: #FEE2E2; color: #991B1B; }
    .badge-info { background-color: #E0F2FE; color: #075985; }
</style>
""", unsafe_allow_html=True)

API_URL = f"http://localhost:{settings.API_PORT}"

SAMPLE_QUESTIONS = [
    "What are the top 5 best-selling products?",
    "What is the total revenue this month?",
    "Which cities generate the highest revenue?",
    "Who are the top 10 customers by spending?",
    "What is the monthly sales trend?",
    "Which product category generates the most revenue?",
    "What is the average order value?",
    "How many orders are currently pending?",
    "Which payment method is most popular?",
    "What are the highest-rated products?",
]


def execute_query(question: str):
    """Executes query via REST API if available, else falls back to local LangGraph workflow."""
    try:
        resp = requests.post(f"{API_URL}/query", json={"question": question}, timeout=25)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    # Fallback to direct LangGraph workflow invocation
    res = run_nl_sql_workflow(question)
    return {
        "question": question,
        "sql_query": res.get("sql_query"),
        "results": res.get("query_results") or [],
        "columns": res.get("columns") or [],
        "row_count": res.get("row_count", 0),
        "explanation": res.get("final_explanation"),
        "execution_time_ms": res.get("execution_time_ms", 0.0),
        "total_duration_ms": res.get("total_duration_ms", 0.0),
        "workflow_status": res.get("workflow_status"),
        "is_valid": res.get("is_valid", False),
        "retry_count": res.get("retry_count", 0),
        "validation_error": res.get("validation_error"),
        "execution_error": res.get("execution_error"),
        "agent_traces": res.get("agent_traces", []),
    }


# Sidebar
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/3081/3081559.png", width=64)
    st.title("System Control")

    # DB Connection Check
    db_status = test_connection()
    if db_status.get("status") == "connected":
        st.success(f"Connected: {db_status.get('dialect').upper()}")
    else:
        st.error(f"DB Error: {db_status.get('error')}")

    st.markdown("---")
    st.subheader("Architecture Agents")
    st.markdown("""
    1. **Planner Agent**: Intent & Join path
    2. **SQL Writer Agent**: Schema-aware SQL
    3. **SQL Validator Agent**: AST & Security
    4. **SQL Executor Agent**: Read-only & Timeout
    5. **Explainer Agent**: Grounded BI Insights
    """)

    st.markdown("---")
    st.subheader("Database Schema")
    with st.expander("Explore 6 Tables"):
        for t_name, t_meta in ECOMMERCE_TABLES.items():
            st.markdown(f"**`{t_name}`**")
            st.caption(t_meta["description"])
            cols = [c["name"] for c in t_meta["columns"]]
            st.code(", ".join(cols), language="text")

# Main content
st.markdown('<div class="main-header">Multi-Agent E-Commerce Analytics</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Ask analytical business questions in plain English and receive accurate, validated PostgreSQL queries and insights.</div>', unsafe_allow_html=True)

# Question input area
col_input, col_btn = st.columns([5, 1])

with col_input:
    # Initialize query input state
    if "input_query" not in st.session_state:
        st.session_state.input_query = SAMPLE_QUESTIONS[0]

    user_query = st.text_input(
        "Enter your natural language analytical question:",
        value=st.session_state.input_query,
        key="query_text_box",
    )

with col_btn:
    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
    ask_button = st.button("Ask Analytics 🚀", type="primary", use_container_width=True)

# Sample question pills
st.markdown("**Sample Analytical Questions:**")
sample_cols = st.columns(5)
for idx, q in enumerate(SAMPLE_QUESTIONS[:5]):
    with sample_cols[idx]:
        if st.button(f"📌 Q{idx+1}", help=q, key=f"sq_{idx}"):
            st.session_state.input_query = q
            st.rerun()

sample_cols2 = st.columns(5)
for idx, q in enumerate(SAMPLE_QUESTIONS[5:]):
    with sample_cols2[idx]:
        if st.button(f"📌 Q{idx+6}", help=q, key=f"sq_{idx+5}"):
            st.session_state.input_query = q
            st.rerun()

st.markdown("---")

# Execution flow
if ask_button or ("last_result" in st.session_state and st.session_state.get("last_question") == user_query):
    with st.spinner("Multi-agent team analyzing question, validating SQL, and fetching results..."):
        result = execute_query(user_query)
        st.session_state.last_result = result
        st.session_state.last_question = user_query

    # Status KPI banner
    col_kpi1, col_kpi2, col_kpi3, col_kpi4 = st.columns(4)
    status = result.get("workflow_status")
    status_badge = "badge-success" if status in ["COMPLETED", "EXECUTED"] else "badge-danger"

    with col_kpi1:
        st.metric("Status", status)
    with col_kpi2:
        st.metric("Rows Returned", result.get("row_count", 0))
    with col_kpi3:
        st.metric("SQL Exec Time", f"{result.get('execution_time_ms', 0):.1f} ms")
    with col_kpi4:
        st.metric("Total Latency", f"{result.get('total_duration_ms', 0):.1f} ms")

    # Workflow Agent Execution Timeline
    with st.expander("Multi-Agent Workflow Execution Trace", expanded=False):
        traces = result.get("agent_traces", [])
        if traces:
            cols = st.columns(len(traces))
            for i, t in enumerate(traces):
                with cols[i]:
                    st.markdown(f"**{t.get('agent_name')}**")
                    t_status = t.get("status")
                    b_class = "badge-success" if t_status in ["SUCCESS", "PASSED"] else "badge-warning"
                    st.markdown(f'<span class="metric-badge {b_class}">{t_status}</span>', unsafe_allow_html=True)
                    st.caption(f"{t.get('duration_ms', 0)} ms")
                    st.text(t.get("output_summary", ""))

    # Tabbed result presentation
    tab_insight, tab_chart, tab_data, tab_sql, tab_raw = st.tabs([
        "💡 Business Insights",
        "📊 Visualization",
        "📋 Data Table",
        "🔍 Validated SQL Query",
        "⚙️ Trace & Diagnostics"
    ])

    with tab_insight:
        st.markdown(result.get("explanation", "No explanation available."))

    with tab_chart:
        rows = result.get("results", [])
        if rows and len(rows) > 0:
            df = pd.DataFrame(rows)
            # Find numerical and categorical columns
            num_cols = df.select_dtypes(include=["number"]).columns.tolist()
            cat_cols = df.select_dtypes(include=["object"]).columns.tolist()

            if len(num_cols) >= 1 and len(cat_cols) >= 1:
                x_col = cat_cols[0]
                y_col = num_cols[0]
                st.subheader(f"{y_col.replace('_', ' ').title()} by {x_col.replace('_', ' ').title()}")
                fig = px.bar(
                    df.head(15),
                    x=x_col,
                    y=y_col,
                    color=x_col,
                    text_auto=".2s",
                    template="plotly_white",
                )
                fig.update_layout(showlegend=False)
                st.plotly_chart(fig, use_container_width=True)
            elif len(num_cols) >= 2:
                fig = px.line(df, x=df.columns[0], y=num_cols[0], markers=True, template="plotly_white")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Results table has single dimension; view details in Data Table tab.")
        else:
            st.info("No records returned to visualize.")

    with tab_data:
        rows = result.get("results", [])
        if rows:
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True)
            csv = df.to_csv(index=False).encode("utf-8")
            st.download_button("Download CSV", data=csv, file_name="analytics_result.csv", mime="text/csv")
        else:
            st.warning("0 rows returned from query.")

    with tab_sql:
        sql = result.get("sql_query", "")
        if sql:
            st.code(sql, language="sql")
            st.markdown(f"**Security Validation**: {'Passed (Read-only SELECT)' if result.get('is_valid') else 'Failed'}")
            st.markdown(f"**Retries Attempted**: {result.get('retry_count', 0)}")
        else:
            st.error("No SQL query generated.")

    with tab_raw:
        st.json(result)
