"""
Agent 1: Planner Agent
Understands natural language question, selects relevant schema,
identifies analytical intent, and produces a structured query plan.
"""

import time
import json
import logging
from typing import Dict, Any
from app.graph.state import AgentState
from app.services.schema_retriever import get_relevant_schema
from app.services.llm_service import invoke_llm

logger = logging.getLogger(__name__)

PLANNER_SYSTEM_PROMPT = """You are a Principal Data Architect and Analytical Query Planner.
Your job is to understand the user's analytical question on an e-commerce database, analyze the provided schema,
and output a comprehensive, structured Query Plan in JSON format.

JSON Schema required:
{
  "intent": "<short intent name, e.g. top_selling_products, monthly_sales_trend>",
  "primary_entity": "<main table, e.g. products, orders, customers>",
  "tables": ["<list of required tables>"],
  "columns": ["<required columns or expressions>"],
  "joins": ["<list of join conditions, e.g. order_items.product_id = products.product_id>"],
  "filters": ["<where conditions, e.g. orders.order_status != 'cancelled'>"],
  "group_by": ["<grouping columns>"],
  "order_by": ["<sorting expressions>"],
  "limit": <integer limit, max 100>,
  "description": "<one-sentence explanation of the analytical approach>"
}

Do not write raw SQL. Only output the JSON object.
"""


def planner_node(state: AgentState) -> Dict[str, Any]:
    start_time = time.time()
    question = state["question"]
    logger.info(f"[Planner Agent] Planning query for question: '{question}'")

    # 1. Retrieve schema-aware context
    relevant_tables, schema_context = get_relevant_schema(question)

    # 2. Invoke LLM / Planner
    prompt = f"""User Question: "{question}"

Relevant Database Schema:
{schema_context}

Generate the structured query plan JSON for this question."""

    response_text = invoke_llm(prompt, system_prompt=PLANNER_SYSTEM_PROMPT, temperature=0.0)

    # 3. Parse JSON response
    try:
        # Strip potential markdown formatting
        cleaned_json = response_text.strip()
        if cleaned_json.startswith("```json"):
            cleaned_json = cleaned_json[7:]
        elif cleaned_json.startswith("```"):
            cleaned_json = cleaned_json[3:]
        if cleaned_json.endswith("```"):
            cleaned_json = cleaned_json[:-3]
        plan = json.loads(cleaned_json.strip())
    except Exception as e:
        logger.warning(f"[Planner Agent] Could not parse LLM output as JSON ({e}), constructing default plan.")
        plan = {
            "intent": "general_analytics",
            "tables": relevant_tables,
            "columns": ["*"],
            "joins": [],
            "filters": [],
            "group_by": [],
            "order_by": [],
            "limit": 100,
            "description": f"Analyzed question: {question}",
        }

    duration_ms = round((time.time() - start_time) * 1000, 2)
    trace = {
        "agent_name": "Planner Agent",
        "status": "SUCCESS",
        "duration_ms": duration_ms,
        "output_summary": f"Selected tables: {relevant_tables}. Intent: {plan.get('intent')}",
        "metadata": {
            "tables": relevant_tables,
            "plan_intent": plan.get("intent"),
        },
    }

    traces = list(state.get("agent_traces", []))
    traces.append(trace)

    return {
        "plan": plan,
        "relevant_tables": relevant_tables,
        "schema_context": schema_context,
        "workflow_status": "PLANNED",
        "agent_traces": traces,
    }
