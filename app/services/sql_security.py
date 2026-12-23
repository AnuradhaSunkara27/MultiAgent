"""
Independent SQL Security and Validation Engine.
Performs programmatic AST parsing, SQL injection detection, SELECT-only enforcement,
table whitelisting, and query complexity checks.
"""

from typing import Dict, Any, List, Set
import re
import sqlparse
from sqlparse.sql import Statement
from sqlparse.tokens import DML, DDL, Keyword
import sqlglot
from sqlglot import exp
from app.database.schema import get_all_table_names

ALLOWED_TABLES: Set[str] = set(get_all_table_names())

FORBIDDEN_KEYWORDS = [
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE", "CREATE",
    "GRANT", "REVOKE", "EXECUTE", "EXEC", "CALL", "VACUUM", "COPY",
    "REPLACE", "MERGE", "RENAME", "ATTACH", "DETACH", "PRAGMA",
    "INFORMATION_SCHEMA.USER_PRIVILEGES", "PG_SHADOW", "PG_AUTHID", "PG_USER",
    "PG_SLEEP", "BENCHMARK", "SLEEP", "XP_CMDSHELL"
]

FORBIDDEN_REGEX = [
    r";\s*(?:SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER)",  # Semicolon statement stacking
    r"--.*(?:DROP|ALTER|INSERT|UPDATE|DELETE)",                # Destructive inline comments
    r"\/\*.*\*\/",                                             # Multi-line comment obscuration
    r"\bUNION\b.*\bSELECT\b.*(?:PG_|INFORMATION_SCHEMA)",     # System catalog extraction
]


def clean_sql_string(sql: str) -> str:
    """Strips markdown code blocks, trailing semicolons, and excess whitespace."""
    cleaned = sql.strip()
    # Strip markdown block wrappers
    if cleaned.startswith("```sql"):
        cleaned = cleaned[6:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()
    # Strip trailing semicolon for uniform handling
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    return cleaned


def validate_sql(raw_sql: str, max_limit: int = 100) -> Dict[str, Any]:
    """
    Validates the generated SQL for safety, grammar, whitelist, and security.
    Returns:
        {
            "is_valid": bool,
            "error": Optional[str],
            "sanitized_sql": str,
            "tables_used": List[str]
        }
    """
    if not raw_sql or not raw_sql.strip():
        return {
            "is_valid": False,
            "error": "Generated SQL query is empty.",
            "sanitized_sql": "",
            "tables_used": [],
        }

    cleaned = clean_sql_string(raw_sql)

    # 1. Regex check for dangerous patterns
    for pattern in FORBIDDEN_REGEX:
        if re.search(pattern, cleaned, re.IGNORECASE | re.DOTALL):
            return {
                "is_valid": False,
                "error": f"Security violation: Detected suspicious SQL pattern matching '{pattern}'",
                "sanitized_sql": cleaned,
                "tables_used": [],
            }

    # 2. Check for multiple statements using sqlparse
    parsed_statements = sqlparse.parse(cleaned)
    if len(parsed_statements) > 1:
        return {
            "is_valid": False,
            "error": "Security violation: Multiple SQL statements are not permitted.",
            "sanitized_sql": cleaned,
            "tables_used": [],
        }

    stmt: Statement = parsed_statements[0]
    first_token = stmt.get_type()
    if first_token != "SELECT":
        return {
            "is_valid": False,
            "error": f"Security violation: Only SELECT queries are permitted (got {first_token}).",
            "sanitized_sql": cleaned,
            "tables_used": [],
        }

    # 3. Forbidden keywords scanning
    upper_sql = cleaned.upper()
    for kw in FORBIDDEN_KEYWORDS:
        # Match as whole word or phrase
        pattern = rf"\b{re.escape(kw)}\b"
        if re.search(pattern, upper_sql):
            return {
                "is_valid": False,
                "error": f"Security violation: Forbidden keyword or operation '{kw}' detected.",
                "sanitized_sql": cleaned,
                "tables_used": [],
            }

    # 4. AST analysis using sqlglot for deep inspection
    try:
        # Parse expression using Postgres dialect
        parsed_ast = sqlglot.parse_one(cleaned, read="postgres")
    except Exception as e:
        # Attempt fallback to generic dialect
        try:
            parsed_ast = sqlglot.parse_one(cleaned)
        except Exception as e_gen:
            return {
                "is_valid": False,
                "error": f"SQL Syntax Error: Unable to parse query AST ({str(e_gen)})",
                "sanitized_sql": cleaned,
                "tables_used": [],
            }

    # AST root must be a Select or Union of Selects
    if not isinstance(parsed_ast, (exp.Select, exp.Union)):
        return {
            "is_valid": False,
            "error": f"Security violation: AST root expression must be a SELECT (got {type(parsed_ast).__name__}).",
            "sanitized_sql": cleaned,
            "tables_used": [],
        }

    # 5. Extract tables and check against whitelist
    tables_found: Set[str] = set()
    for table_exp in parsed_ast.find_all(exp.Table):
        tbl_name = table_exp.name.lower()
        tables_found.add(tbl_name)

    # Disallow queries referencing unauthorized tables or system catalogs
    invalid_tables = tables_found - ALLOWED_TABLES
    if invalid_tables:
        return {
            "is_valid": False,
            "error": f"Security violation: Referenced table(s) {list(invalid_tables)} not in schema whitelist ({sorted(list(ALLOWED_TABLES))}).",
            "sanitized_sql": cleaned,
            "tables_used": list(tables_found),
        }

    # 6. Enforce LIMIT <= max_limit
    limit_exp = parsed_ast.args.get("limit")
    if limit_exp is not None:
        try:
            limit_val = int(limit_exp.expression.this)
            if limit_val > max_limit or limit_val <= 0:
                parsed_ast.set("limit", None)
                parsed_ast = parsed_ast.limit(max_limit)
        except Exception:
            parsed_ast.set("limit", None)
            parsed_ast = parsed_ast.limit(max_limit)
    else:
        # Inject LIMIT clause
        parsed_ast = parsed_ast.limit(max_limit)

    # Generate final sanitized SQL (PostgreSQL dialect)
    final_sql = parsed_ast.sql(dialect="postgres")

    return {
        "is_valid": True,
        "error": None,
        "sanitized_sql": final_sql,
        "tables_used": list(tables_found),
    }
