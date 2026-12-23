"""
Database schema definitions and metadata for schema-aware context injection.
Contains table definitions, relationships, column types, descriptions, and sample categories.
"""

from typing import Dict, List, Any

ECOMMERCE_TABLES: Dict[str, Dict[str, Any]] = {
    "customers": {
        "description": "Information about registered e-commerce customers.",
        "columns": [
            {"name": "customer_id", "type": "INTEGER", "pk": True, "description": "Unique identifier for customer"},
            {"name": "customer_name", "type": "VARCHAR(100)", "pk": False, "description": "Full name of the customer"},
            {"name": "email", "type": "VARCHAR(150)", "pk": False, "description": "Customer email address (unique)"},
            {"name": "city", "type": "VARCHAR(100)", "pk": False, "description": "City where the customer resides"},
            {"name": "state", "type": "VARCHAR(50)", "pk": False, "description": "State/Province code or name"},
            {"name": "signup_date", "type": "TIMESTAMP", "pk": False, "description": "Date and time the customer registered"},
        ],
        "relationships": [
            "orders.customer_id -> customers.customer_id (One customer has many orders)",
            "reviews.customer_id -> customers.customer_id (One customer writes many reviews)",
        ],
    },
    "products": {
        "description": "Catalog of products available for sale in the e-commerce store.",
        "columns": [
            {"name": "product_id", "type": "INTEGER", "pk": True, "description": "Unique identifier for product"},
            {"name": "product_name", "type": "VARCHAR(200)", "pk": False, "description": "Name / title of the product"},
            {"name": "category", "type": "VARCHAR(100)", "pk": False, "description": "Product category (e.g., Electronics, Apparel, Home & Kitchen, Books, Beauty, Sports, Toys)"},
            {"name": "price", "type": "FLOAT", "pk": False, "description": "Current selling price in USD"},
            {"name": "stock_quantity", "type": "INTEGER", "pk": False, "description": "Current inventory stock count in warehouse"},
        ],
        "relationships": [
            "order_items.product_id -> products.product_id (One product appears in many order items)",
            "reviews.product_id -> products.product_id (One product has many customer reviews)",
        ],
    },
    "orders": {
        "description": "Sales orders placed by customers.",
        "columns": [
            {"name": "order_id", "type": "INTEGER", "pk": True, "description": "Unique identifier for order"},
            {"name": "customer_id", "type": "INTEGER", "pk": False, "fk": "customers.customer_id", "description": "Customer who placed the order"},
            {"name": "order_date", "type": "TIMESTAMP", "pk": False, "description": "Timestamp when the order was placed"},
            {"name": "order_status", "type": "VARCHAR(50)", "pk": False, "description": "Status of the order: 'delivered', 'shipped', 'processing', 'cancelled', 'pending'"},
            {"name": "total_amount", "type": "FLOAT", "pk": False, "description": "Total order monetary value in USD"},
            {"name": "payment_method", "type": "VARCHAR(50)", "pk": False, "description": "Primary payment method: 'credit_card', 'paypal', 'debit_card', 'bank_transfer', 'apple_pay'"},
        ],
        "relationships": [
            "orders.customer_id -> customers.customer_id",
            "order_items.order_id -> orders.order_id (One order has many order items)",
            "payments.order_id -> orders.order_id (One order has associated payment)",
        ],
    },
    "order_items": {
        "description": "Line items contained within each order, recording product purchased, quantity, and unit price.",
        "columns": [
            {"name": "order_item_id", "type": "INTEGER", "pk": True, "description": "Unique identifier for order item line"},
            {"name": "order_id", "type": "INTEGER", "pk": False, "fk": "orders.order_id", "description": "Reference to parent order"},
            {"name": "product_id", "type": "INTEGER", "pk": False, "fk": "products.product_id", "description": "Reference to product purchased"},
            {"name": "quantity", "type": "INTEGER", "pk": False, "description": "Quantity of product units purchased in this order"},
            {"name": "unit_price", "type": "FLOAT", "pk": False, "description": "Price per unit at time of purchase"},
        ],
        "relationships": [
            "order_items.order_id -> orders.order_id",
            "order_items.product_id -> products.product_id",
        ],
    },
    "payments": {
        "description": "Payment transactions recorded for each order.",
        "columns": [
            {"name": "payment_id", "type": "INTEGER", "pk": True, "description": "Unique identifier for payment record"},
            {"name": "order_id", "type": "INTEGER", "pk": False, "fk": "orders.order_id", "description": "Reference to the order being paid"},
            {"name": "payment_date", "type": "TIMESTAMP", "pk": False, "description": "Date and time payment was initiated/settled"},
            {"name": "payment_status", "type": "VARCHAR(50)", "pk": False, "description": "Status of payment: 'completed', 'pending', 'failed', 'refunded'"},
            {"name": "payment_amount", "type": "FLOAT", "pk": False, "description": "Monetary amount paid in USD"},
        ],
        "relationships": [
            "payments.order_id -> orders.order_id",
        ],
    },
    "reviews": {
        "description": "Customer reviews and product ratings.",
        "columns": [
            {"name": "review_id", "type": "INTEGER", "pk": True, "description": "Unique identifier for customer review"},
            {"name": "customer_id", "type": "INTEGER", "pk": False, "fk": "customers.customer_id", "description": "Customer who wrote the review"},
            {"name": "product_id", "type": "INTEGER", "pk": False, "fk": "products.product_id", "description": "Product being reviewed"},
            {"name": "rating", "type": "INTEGER", "pk": False, "description": "Numeric star rating from 1 (worst) to 5 (best)"},
            {"name": "review_text", "type": "TEXT", "pk": False, "description": "Textual feedback/comment written by the customer"},
            {"name": "review_date", "type": "TIMESTAMP", "pk": False, "description": "Date and time the review was posted"},
        ],
        "relationships": [
            "reviews.customer_id -> customers.customer_id",
            "reviews.product_id -> products.product_id",
        ],
    },
}


def get_all_table_names() -> List[str]:
    return list(ECOMMERCE_TABLES.keys())


def get_table_schema_ddl(table_name: str) -> str:
    """Returns clean CREATE TABLE representation for LLM prompt context."""
    table = ECOMMERCE_TABLES.get(table_name)
    if not table:
        return ""
    lines = [f"-- {table['description']}", f"CREATE TABLE {table_name} ("]
    col_defs = []
    for col in table["columns"]:
        col_def = f"    {col['name']} {col['type']}"
        if col.get("pk"):
            col_def += " PRIMARY KEY"
        if col.get("fk"):
            col_def += f" REFERENCES {col['fk']}"
        col_def += f" -- {col['description']}"
        col_defs.append(col_def)
    lines.append(",\n".join(col_defs))
    lines.append(");")
    if table.get("relationships"):
        lines.append("-- Key Relationships:")
        for rel in table["relationships"]:
            lines.append(f"--   {rel}")
    return "\n".join(lines)


def get_compact_schema_for_tables(table_names: List[str]) -> str:
    """Returns formatted schema text for only the requested tables."""
    chunks = []
    for t in table_names:
        ddl = get_table_schema_ddl(t)
        if ddl:
            chunks.append(ddl)
    return "\n\n".join(chunks)
