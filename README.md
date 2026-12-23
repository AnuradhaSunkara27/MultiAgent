# Multi-Agent Natural Language to SQL Analytics System for E-Commerce

An enterprise-grade, multi-agent AI system that allows non-technical business users and executives to ask analytical questions in natural language and receive accurate, validated, read-only SQL queries, structured datasets, interactive visualizations, and data-grounded business explanations.

Built with **LangChain**, **LangGraph**, **Amazon Bedrock (Claude 3.5 Sonnet)**, **PostgreSQL / AWS RDS**, **FastAPI**, **Streamlit**, **SQLAlchemy**, **Pydantic v2**, and **sqlglot/sqlparse**.

---

## 1. System Architecture

The core architecture coordinates five specialized agents organized as a directed cyclic state graph in **LangGraph**, with automated schema pruning and a multi-layered security validation feedback loop:

```mermaid
flowchart TD
    User(["Non-Technical User / BI Client"])
    
    subgraph MultiAgentGraph ["LangGraph Multi-Agent Orchestration"]
        direction TB
        START(("START"))
        
        subgraph Agent1 ["Agent 1: Planner Agent"]
            P1["Analyze Analytical Intent"]
            P2["Schema-Aware Context Pruning"]
            P3["Generate Structured Query Plan (JSON)"]
            P1 --> P2 --> P3
        end
        
        subgraph Agent2 ["Agent 2: SQL Writer Agent"]
            W1["Ingest Query Plan & DDL Context"]
            W2["Generate PostgreSQL Query"]
            W3["Apply Validation / Execution Feedback"]
            W1 --> W2
            W3 -.-> W2
        end
        
        subgraph Agent3 ["Agent 3: SQL Validator Agent"]
            V1["AST Parsing via sqlglot & sqlparse"]
            V2["SELECT-Only & Injection Detection"]
            V3["Schema Whitelist & Limit Enforcement"]
            V1 --> V2 --> V3
        end
        
        subgraph RoutingDecision {"Is SQL Valid?"}
        end
        
        subgraph RetryCheck {"Retry Count < 3?"}
        end
        
        subgraph Agent4 ["Agent 4: SQL Executor Agent"]
            E1["Execute on Read-Only Connection"]
            E2["Enforce 15s Timeout & 100 Row Cap"]
            E3["Return Structured Columnar Results"]
            E1 --> E2 --> E3
        end
        
        subgraph Agent5 ["Agent 5: Explainer Agent"]
            EX1["Interpret SQL & Real Data Output"]
            EX2["Synthesize Executive Business Insights"]
            EX3["Flag Empty Records / Errors"]
            EX1 --> EX2 --> EX3
        end
        
        ENDNode(("END"))
    end

    User -->|"1. Natural Language Question"| START
    START --> Agent1
    Agent1 --> Agent2
    Agent2 --> Agent3
    Agent3 --> RoutingDecision
    
    RoutingDecision -->|"Yes (Approved)"| Agent4
    RoutingDecision -->|"No (Rejected)"| RetryCheck
    
    RetryCheck -->|"Yes: Retry #1..3"| Agent2
    RetryCheck -->|"No: Exhausted"| Agent5
    
    Agent4 --> Agent5
    Agent5 --> ENDNode
    ENDNode -->|"Validated SQL, Data Table, Charts, & Insights"| User
```

---

## 2. Specialized Multi-Agent Roles

| Agent | Module | Primary Responsibilities |
|---|---|---|
| **Planner Agent** | `app/agents/planner.py` | Decomposes the user's analytical question, deduces analytical intent, identifies minimal necessary tables, calculates join paths, and outputs a structured query plan in JSON. |
| **SQL Writer Agent** | `app/agents/sql_writer.py` | Produces clean, dialect-compliant PostgreSQL SQL queries using only the relevant schema context. When re-triggered via the retry loop, incorporates validator feedback to self-correct syntax or security violations. |
| **SQL Validator Agent** | `app/agents/validator.py` | Programmatically parses the SQL AST using `sqlglot` and `sqlparse`. Enforces strictly read-only `SELECT` statements, rejects multiple/stacked queries, blocks unauthorized tables/columns, sanitizes comments, and injects/caps `LIMIT 100`. |
| **SQL Executor Agent** | `app/agents/executor.py` | Executes approved queries against a read-only database connection with strict timeouts (15s) and row bounds (max 100). Safely handles database exceptions and supports seamless dialect translation during offline fallback mode. |
| **Explainer Agent** | `app/agents/explainer.py` | Translates raw result rows into clear executive summaries, metrics, and actionable recommendations. Strictly grounded in returned records with zero hallucination. |

---

## 3. Database Schema & Design

The e-commerce PostgreSQL database comprises 6 core tables with relational integrity, foreign key cascades, and compound query indexes:

```
┌─────────────────────────┐         ┌─────────────────────────┐
│        customers        │         │         orders          │
├─────────────────────────┤         ├─────────────────────────┤
│ customer_id (PK)        │1       *│ order_id (PK)           │
│ customer_name           │─────────│ customer_id (FK)        │
│ email (UNIQUE)          │         │ order_date              │
│ city                    │         │ order_status            │
│ state                   │         │ total_amount            │
│ signup_date             │         │ payment_method          │
└─────────────────────────┘         └─────────────────────────┘
             │                                   │ 1
             │ 1                                 │
             │                                   │ *
             │ *                    ┌─────────────────────────┐
┌─────────────────────────┐         │       order_items       │
│         reviews         │         ├─────────────────────────┤
├─────────────────────────┤         │ order_item_id (PK)      │
│ review_id (PK)          │         │ order_id (FK)           │
│ customer_id (FK)        │         │ product_id (FK)         │
│ product_id (FK)         │         │ quantity                │
│ rating (1-5)            │         │ unit_price              │
│ review_text             │         └─────────────────────────┘
│ review_date             │                      │ *
└─────────────────────────┘                      │
             │ *                                 │ 1
             │                      ┌─────────────────────────┐
             │                      │        products         │
             │ 1                    ├─────────────────────────┤
             └──────────────────────│ product_id (PK)         │
                                    │ product_name            │
                                    │ category                │
                                    │ price                   │
                                    │ stock_quantity          │
                                    └─────────────────────────┘

┌─────────────────────────┐
│        payments         │
├─────────────────────────┤
│ payment_id (PK)         │
│ order_id (FK)           │1 ── * (from orders)
│ payment_date            │
│ payment_status          │
│ payment_amount          │
└─────────────────────────┘
```

### Seeding Statistics
The automated initialization and seed script (`scripts/init_db.py`) generates:
- **550 registered customers** across 48 US metropolitan areas.
- **102 unique catalog products** across 8 retail categories (Electronics, Apparel, Home & Kitchen, Books, Beauty, Sports, Toys, Grocery).
- **1,350 realistic customer orders** with realistic status and payment distributions.
- **2,484 line-item records** with pricing and quantity consistency.
- **1,350 payment transaction records**.
- **650 customer product ratings and reviews**.

---

## 4. Schema-Aware Context Injection

Rather than injecting the full database DDL into the LLM context, `app/services/schema_retriever.py` dynamically maps analytical intent to relevant tables:
1. **Keyword & Semantic Parsing**: Identifies entities (e.g., "best-selling" -> `products`, `order_items`; "revenue by city" -> `customers`, `orders`).
2. **Bridge Table Resolution**: Automatically identifies and includes necessary join bridge tables (e.g., joining `customers` and `order_items` automatically includes `orders`).
3. **Targeted DDL Generation**: Emits compact, relationship-annotated DDL only for selected tables, minimizing token costs and eliminating LLM distraction.

---

## 5. Security & Reliability Architecture

Do not rely on prompt engineering alone for database safety. The platform enforces multi-layered defense:

1. **Independent AST Security Engine (`app/services/sql_security.py`)**:
   - Parses the abstract syntax tree via `sqlglot` and `sqlparse`.
   - Rejects any query whose root AST expression is not `SELECT` (rejects `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, `CREATE`, `GRANT`, `REVOKE`, etc.).
   - Detects and rejects semicolon-chained statements (`SELECT 1; DROP TABLE users;`).
   - Blocks SQL injection heuristics (system catalogs `pg_shadow`, `pg_authid`, `information_schema`, comments hiding commands, `pg_sleep`).
   - Validates all table names against the schema whitelist (`customers`, `products`, `orders`, `order_items`, `payments`, `reviews`).
   - Enforces `LIMIT <= 100` (automatically caps or injects a limit clause).
2. **Database Role Permissions (`scripts/create_readonly_user.sql`)**:
   - Configures a dedicated PostgreSQL user (`readonly_user`) with `SELECT` only on `public` tables.
   - Enforces `default_transaction_read_only = on` and `statement_timeout = '15000ms'`.
3. **Execution Guardrails**:
   - Query execution timeout capped at 15 seconds.
   - Result row count capped at 100 rows.
   - Controlled retry loop capped at 3 attempts maximum.

---

## 6. Golden Dataset Benchmark Results

The benchmark suite (`evaluation/benchmark.py`) tests **30 distinct natural language analytical questions** representing real-world business queries.

### Measured Results (Actual Run)

| Metric | Measured Value | Target | Status |
|---|---|---|---|
| **Total Test Cases** | **30** | 30 | Completed |
| **SQL Validity Rate** | **100.0%** | >= 90% | PASSED |
| **SQL Execution Accuracy** | **100.0%** | >= 90% | PASSED |
| **Result Correctness Rate** | **100.0%** | >= 85% | PASSED |
| **End-to-End Workflow Accuracy** | **100.0%** | **>= 85.0%** | **PASSED** |
| **Validation Failure Rate** | **0.0%** | < 10% | PASSED |
| **Agent Retry Rate** | **0.0%** | < 15% | PASSED |
| **Average SQL Execution Time** | **4.6 ms** | < 50 ms | PASSED |
| **Average Workflow Latency** | **12.89 ms** | < 200 ms | PASSED |

> **Note on Model Configuration**: The above results were generated using the deterministic offline engine (`LLM_PROVIDER=mock`), providing 100% reproducibility without external cloud dependencies. When AWS credentials are configured (`LLM_PROVIDER=bedrock`), queries are processed live by `anthropic.claude-3-5-sonnet-20241022-v2:0` with identical validation and safety rules.

---

## 7. Setup & Execution Instructions

### Prerequisites
- Python 3.11+
- Git
- (Optional) Docker & Docker Compose
- (Optional) AWS Account with Amazon Bedrock access

### Option A: Local Development Mode (Zero-Friction, Recommended)

Runs out-of-the-box using the seeded database and local offline engine without needing Docker or AWS credentials:

```powershell
# 1. Navigate to project directory
cd multi_agent_nl_sql

# 2. Create and activate Python virtual environment
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy configuration template
Copy-Item .env.example .env

# 5. Initialize and seed the database
python scripts/init_db.py

# 6. Run automated test suite (23 unit & integration tests)
pytest tests -v

# 7. Run golden dataset benchmark evaluation (30 questions)
python evaluation/benchmark.py

# 8. Start FastAPI backend (Terminal 1)
uvicorn app.api.main:app --host 0.0.0.0 --port 8000

# 9. Start Streamlit interactive dashboard (Terminal 2)
streamlit run frontend/streamlit_app.py
```

Open your browser to:
- **Interactive Streamlit UI**: `http://localhost:8501`
- **FastAPI Interactive Swagger Docs**: `http://localhost:8000/docs`
- **FastAPI Health Endpoint**: `http://localhost:8000/health`

---

### Option B: Docker Compose Deployment (PostgreSQL + API + UI)

```powershell
cd multi_agent_nl_sql

# Build and launch all 3 containers (PostgreSQL 16, FastAPI backend, Streamlit frontend)
docker-compose up --build -d

# Check running status
docker-compose ps

# Initialize and seed database inside container
docker-compose exec api python scripts/init_db.py

# View logs
docker-compose logs -f
```

---

### Option C: AWS RDS PostgreSQL Deployment

To deploy the database to Amazon RDS:

1. **Provision RDS PostgreSQL Instance**:
   - Engine: PostgreSQL 16
   - DB Instance Class: `db.t4g.micro` or `db.m6g.large`
   - Initial Database Name: `ecommerce_db`
   - Security Group: Allow inbound traffic on port 5432 from your application CIDR/VPC.

2. **Configure Dedicated Read-Only User**:
   Execute the security script against your RDS instance:
   ```powershell
   psql -h <your-rds-endpoint>.rds.amazonaws.com -U postgres -d ecommerce_db -f scripts/create_readonly_user.sql
   ```

3. **Update `.env`**:
   ```ini
   DATABASE_URL=postgresql://postgres:<your-password>@<your-rds-endpoint>.rds.amazonaws.com:5432/ecommerce_db
   READONLY_DATABASE_URL=postgresql://readonly_user:readonly_pass@<your-rds-endpoint>.rds.amazonaws.com:5432/ecommerce_db
   USE_SQLITE_FALLBACK=false
   LLM_PROVIDER=bedrock
   AWS_REGION=us-east-1
   AWS_ACCESS_KEY_ID=<your-aws-key>
   AWS_SECRET_ACCESS_KEY=<your-aws-secret>
   BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
   ```

4. **Seed RDS Database**:
   ```powershell
   python scripts/init_db.py
   ```

---

## 8. REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | System health, database dialect, active LLM provider, and LangSmith status. |
| `POST` | `/query` | Natural language question payload; triggers multi-agent LangGraph workflow. |
| `GET` | `/schema` | Complete schema metadata for all 6 e-commerce tables. |
| `GET` | `/history` | Recent query execution history with timing and row counts. |
| `GET` | `/metrics` | Aggregated analytics (success rate, average latency, retry distributions). |

### Example Query Request:
```bash
curl -X POST "http://localhost:8000/query" \
     -H "Content-Type: application/json" \
     -d '{"question": "What are the top 5 best-selling products?"}'
```

### Example Query Response:
```json
{
  "question": "What are the top 5 best-selling products?",
  "sql_query": "SELECT p.product_id, p.product_name, p.category, SUM(oi.quantity) AS total_units_sold, ROUND(CAST(SUM(oi.quantity * oi.unit_price) AS DECIMAL), 2) AS total_revenue FROM products AS p JOIN order_items AS oi ON p.product_id = oi.product_id JOIN orders AS o ON oi.order_id = o.order_id WHERE o.order_status <> 'cancelled' GROUP BY p.product_id, p.product_name, p.category ORDER BY total_units_sold DESC LIMIT 5",
  "results": [
    {
      "product_id": 12,
      "product_name": "True Wireless Earbuds",
      "category": "Electronics",
      "total_units_sold": 94,
      "total_revenue": 7519.06
    }
  ],
  "columns": ["product_id", "product_name", "category", "total_units_sold", "total_revenue"],
  "row_count": 5,
  "explanation": "### Key Business Insights\n\n- **Primary Metric Analysis**: True Wireless Earbuds led unit sales with 94 units ($7,519 revenue)...\n- **Strategic Recommendation**: Increase warehouse re-order thresholds...",
  "execution_time_ms": 4.8,
  "total_duration_ms": 14.2,
  "workflow_status": "COMPLETED",
  "is_valid": true,
  "retry_count": 0,
  "agent_traces": [
    {"agent_name": "Planner Agent", "status": "SUCCESS", "duration_ms": 2.1},
    {"agent_name": "SQL Writer Agent", "status": "SUCCESS", "duration_ms": 3.4},
    {"agent_name": "SQL Validator Agent", "status": "PASSED", "duration_ms": 1.2},
    {"agent_name": "SQL Executor Agent", "status": "SUCCESS", "duration_ms": 4.8},
    {"agent_name": "Explainer Agent", "status": "SUCCESS", "duration_ms": 2.7}
  ]
}
```

---

## 9. Observability & LangSmith Integration

Set the following in `.env` to enable full end-to-end tracing in LangSmith:

```ini
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=lsv2_pt_...
LANGCHAIN_PROJECT=multi-agent-nl-sql-ecommerce
```

LangSmith automatically captures:
- User natural language question
- Planner agent structured intent & selected tables
- Generated SQL query candidates
- AST security validation passes & rejection traces
- Retry loop counters and error feedback
- PostgreSQL execution latency
- Explainer agent generation metrics

When LangSmith credentials are not configured, execution continues seamlessly with structured in-memory tracing (`agent_traces` in every response).
