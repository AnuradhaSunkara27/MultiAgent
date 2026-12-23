"""
Schema-aware context retriever.
Selects only the database tables and relational context strictly needed
for answering the user's natural language question, avoiding context clutter.
"""

from typing import List, Tuple, Set
import re
from app.database.schema import get_compact_schema_for_tables, ECOMMERCE_TABLES

# Semantic keyword mappings to table relevance
KEYWORD_MAPPINGS = {
    "customers": [
        "customer", "customers", "client", "clients", "buyer", "buyers",
        "city", "cities", "state", "states", "signup", "registered", "who bought", "spending", "spend", "user", "users"
    ],
    "products": [
        "product", "products", "item", "items", "category", "categories",
        "price", "prices", "stock", "inventory", "best-selling", "top-selling",
        "expensive", "cheap", "catalog"
    ],
    "orders": [
        "order", "orders", "sales", "revenue", "sale", "bought", "purchased",
        "month", "monthly", "trend", "status", "pending", "delivered",
        "shipped", "cancelled", "payment method", "average order value", "aov", "spending"
    ],
    "order_items": [
        "quantity", "units", "quantity sold", "units sold", "best-selling",
        "top-selling", "unit price", "line item", "items per order", "volume"
    ],
    "payments": [
        "payment", "payments", "paid", "payment method", "payment status",
        "paypal", "credit card", "apple pay", "refund", "refunded", "failed payment"
    ],
    "reviews": [
        "review", "reviews", "rating", "ratings", "stars", "highest-rated",
        "top-rated", "lowest-rated", "feedback", "comment", "satisfaction"
    ],
}


def analyze_intent_tables(question: str) -> List[str]:
    """
    Analyzes the user's question and returns the set of relevant table names,
    guaranteeing relational integrity by including necessary join bridge tables.
    """
    clean_q = question.lower()
    scores: dict[str, int] = {table: 0 for table in ECOMMERCE_TABLES}

    # Match keywords
    for table, keywords in KEYWORD_MAPPINGS.items():
        for kw in keywords:
            # Word boundary check for short terms
            pattern = rf"\b{re.escape(kw)}\b"
            matches = len(re.findall(pattern, clean_q))
            if matches > 0:
                scores[table] += matches * 2

    # Selected tables with score > 0
    selected: Set[str] = {tbl for tbl, score in scores.items() if score > 0}

    # Fallback if no specific keywords matched
    if not selected:
        selected = {"orders", "products"}

    # Special intent deductions
    if "best-selling" in clean_q or "top-selling" in clean_q or "units sold" in clean_q:
        selected.add("products")
        selected.add("order_items")
    if "revenue" in clean_q or "sales" in clean_q or "spending" in clean_q or "spent" in clean_q:
        selected.add("orders")
    if "rated" in clean_q or "rating" in clean_q or "stars" in clean_q:
        selected.add("reviews")
        selected.add("products")
    if "city" in clean_q or "state" in clean_q or "who" in clean_q:
        selected.add("customers")

    # Bridge table resolution for proper relational joins:
    # 1. If customers and order_items or products are needed for sales, orders is the bridge
    if ("customers" in selected and "order_items" in selected) or ("customers" in selected and "products" in selected and ("sales" in clean_q or "revenue" in clean_q or "bought" in clean_q or "orders" in clean_q)):
        selected.add("orders")

    # 2. If products and orders need to connect via items
    if "products" in selected and "orders" in selected and ("best" in clean_q or "sold" in clean_q or "quantity" in clean_q or "revenue" in clean_q):
        selected.add("order_items")

    # 3. If payments and customers need to join, orders is the bridge
    if "payments" in selected and "customers" in selected:
        selected.add("orders")

    sorted_selected = sorted(list(selected))
    return sorted_selected


def get_relevant_schema(question: str) -> Tuple[List[str], str]:
    """
    Retrieves the minimal schema context required for the question.
    Returns (table_names_list, formatted_ddl_context).
    """
    tables = analyze_intent_tables(question)
    schema_context = get_compact_schema_for_tables(tables)
    return tables, schema_context
