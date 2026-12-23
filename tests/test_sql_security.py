"""
Unit tests for SQL Security and Validator logic.
Ensures rigorous programmatic enforcement against injections, mutations, and syntax flaws.
"""

import pytest
from app.services.sql_security import validate_sql


def test_valid_select_query():
    sql = "SELECT product_id, product_name, price FROM products WHERE price > 50 ORDER BY price DESC LIMIT 10;"
    res = validate_sql(sql)
    assert res["is_valid"] is True
    assert res["error"] is None
    assert "products" in res["tables_used"]


def test_reject_insert_dml():
    sql = "INSERT INTO products (product_name, category, price) VALUES ('Hacked', 'Electronics', 10.0);"
    res = validate_sql(sql)
    assert res["is_valid"] is False
    assert "Security violation" in res["error"]


def test_reject_update_dml():
    sql = "UPDATE products SET price = 0.0 WHERE category = 'Electronics';"
    res = validate_sql(sql)
    assert res["is_valid"] is False
    assert "Security violation" in res["error"]


def test_reject_delete_dml():
    sql = "DELETE FROM customers WHERE customer_id = 1;"
    res = validate_sql(sql)
    assert res["is_valid"] is False
    assert "Security violation" in res["error"]


def test_reject_drop_table_ddl():
    sql = "DROP TABLE orders CASCADE;"
    res = validate_sql(sql)
    assert res["is_valid"] is False
    assert "Security violation" in res["error"]


def test_reject_alter_table_ddl():
    sql = "ALTER TABLE customers ADD COLUMN is_admin BOOLEAN;"
    res = validate_sql(sql)
    assert res["is_valid"] is False
    assert "Security violation" in res["error"]


def test_reject_multiple_statements_semicolon():
    sql = "SELECT * FROM products; DROP TABLE customers;"
    res = validate_sql(sql)
    assert res["is_valid"] is False
    assert "Security violation" in res["error"]


def test_reject_unauthorized_table():
    sql = "SELECT * FROM auth_tokens WHERE user_id = 5;"
    res = validate_sql(sql)
    assert res["is_valid"] is False
    assert "whitelist" in res["error"].lower()


def test_reject_system_catalog_injection():
    sql = "SELECT * FROM products UNION SELECT usename, passwd FROM pg_shadow;"
    res = validate_sql(sql)
    assert res["is_valid"] is False
    assert "Security violation" in res["error"]


def test_limit_enforcement_and_capping():
    # Query without LIMIT gets LIMIT 100 injected
    sql_no_limit = "SELECT product_name FROM products;"
    res1 = validate_sql(sql_no_limit, max_limit=100)
    assert res1["is_valid"] is True
    assert "LIMIT 100" in res1["sanitized_sql"].upper()

    # Query with excessive LIMIT gets capped
    sql_excess_limit = "SELECT product_name FROM products LIMIT 5000;"
    res2 = validate_sql(sql_excess_limit, max_limit=100)
    assert res2["is_valid"] is True
    assert "LIMIT 100" in res2["sanitized_sql"].upper()
