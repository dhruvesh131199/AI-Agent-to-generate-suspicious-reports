from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2.extras
import openpyxl
import os
import base64
import json
from openai import OpenAI
from schema_context import build_schema_context

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from database.db_connection import get_db_connection
from datetime import datetime, date
from decimal import Decimal

def json_serial(obj):
    """Handle types PostgreSQL returns that json.dumps can't handle by default."""
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Type {type(obj)} not serializable")

app = Flask(__name__)
CORS(app)

# OpenRouter is OpenAI-compatible. Override model via OPENROUTER_MODEL if needed.
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-5.6-sol")
_llm_client = None


def get_llm_client() -> OpenAI:
    global _llm_client
    if _llm_client is None:
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY is not set")
        _llm_client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers={
                "HTTP-Referer": os.getenv(
                    "OPENROUTER_HTTP_REFERER",
                    "https://ai-agent-to-generate-suspicious-reports.onrender.com",
                ),
                "X-Title": os.getenv("OPENROUTER_APP_TITLE", "Suspicious Reports Agent"),
            },
        )
    return _llm_client

# ── Tool definitions ──────────────────────────────────────────────────────────

TOOLS = [

    {
        "type": "function",
        "function": {
            "name": "present_query",
            "description": (
                "Present the SQL query to the user for approval. "
                "ALWAYS call this tool after writing a query — never write SQL in plain text. "
                "This pauses execution until the user approves. "
                "Do NOT call run_query before calling present_query first."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": "The SQL SELECT query to show the user.",
                    },
                    "explanation": {
                        "type": "string",
                        "description": "1-2 sentences explaining what this query does.",
                    },
                },
                "required": ["sql", "explanation"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_query",
            "description": (
                "Executes the approved SQL query against the database. "
                "Only call this after present_query has been called AND the user has approved."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": "The approved SQL SELECT query to execute.",
                    }
                },
                "required": ["sql"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_excel",
            "description": (
                "Takes query results and creates a formatted Excel report. "
                "Call this after run_query returns data."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "rows": {
                        "type": "array",
                        "description": "The rows returned by run_query.",
                        "items": {"type": "object"},
                    },
                    "filename": {
                        "type": "string",
                        "description": "Filename for the Excel file, e.g. suspicious_report.xlsx",
                    },
                },
                "required": ["rows"],
            },
        },
    },
]

def build_system_prompt() -> str:
    """Builds the system prompt with live schema context injected."""
    schema_context = build_schema_context()  # pass table list here when scaling
    return f"""You are a financial fraud analyst assistant with access to a PostgreSQL database.

{schema_context}

Follow these steps exactly every time:
1. You already have the full schema above — do NOT call get_schema.
2. Write the SQL query using ONLY the tables and columns listed above.
3. Call present_query with the SQL and a short explanation. NEVER write SQL as plain text.
4. Stop and wait. Do NOT call run_query. The user must approve first.
5. Once told the user approved, call run_query with the exact same SQL.
6. After run_query returns rows, call create_excel to generate the report.
7. Summarize how many records were found and why they are suspicious.

CRITICAL: Only use tables and columns that exist in the schema above.
CRITICAL: Never write SQL as plain text. Always call present_query.
CRITICAL: Never call run_query before the user approves."""


# ── Tool implementations ──────────────────────────────────────────────────────

def tool_get_schema() -> str:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    if not rows:
        return "No tables found in public schema."
    schema = {}
    for table, column, dtype in rows:
        schema.setdefault(table, []).append(f"  {column} ({dtype})")
    lines = []
    for table, cols in schema.items():
        lines.append(f"Table: {table}")
        lines.extend(cols)
        lines.append("")
    return "\n".join(lines)


def serialize_row(row: dict) -> dict:
    """Convert any non-JSON-safe types in a DB row to strings."""
    result = {}
    for k, v in row.items():
        if isinstance(v, (datetime, date)):
            result[k] = v.isoformat()
        elif isinstance(v, Decimal):
            result[k] = float(v)
        else:
            result[k] = v
    return result

def tool_run_query(sql: str) -> dict:
    sql = sql.strip()
    normalized = sql.lower()
    if not (normalized.startswith("select") or normalized.startswith("with")):
        return {"error": "Only SELECT queries are permitted.", "rows": []}
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cur.execute(sql)
        rows = [serialize_row(dict(r)) for r in cur.fetchmany(500)]
        return {"rows": rows, "count": len(rows)}
    except Exception as e:
        return {"error": str(e), "rows": []}
    finally:
        cur.close()
        conn.close()


def tool_create_excel(rows: list, filename: str = "report.xlsx") -> dict:
    if not rows:
        return {"error": "No data to write.", "filename": filename}
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Suspicious Transactions"
    from openpyxl.styles import Font, PatternFill
    headers = list(rows[0].keys())
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1a472a")
    for row in rows:
        ws.append([str(row.get(h, "")) for h in headers])
    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 50)
    import io
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode("utf-8")
    return {"filename": filename, "base64": encoded, "count": len(rows)}


# ── Tool dispatcher ───────────────────────────────────────────────────────────

def dispatch_tool(tool_name: str, tool_input: dict) -> str:
    if tool_name == "get_schema":
        schema = tool_get_schema()
        app.config["LAST_SCHEMA"] = schema
        return schema
    elif tool_name == "run_query":
        result = tool_run_query(tool_input.get("sql", ""))
        rows = result.get("rows", [])
        count = result.get("count", 0)
        error = result.get("error", None)
        if error:
            return json.dumps({"error": error}, default=json_serial)
        # Only send first 3 rows back to LLM — it only needs them for create_excel
        # Full rows are stored separately and returned to frontend directly
        app.config["LAST_ROWS"] = rows
        preview = rows[:3]
        return json.dumps({"count": count, "preview": preview, "note": f"Query returned {count} rows. Full data stored. Call create_excel to generate report."}, default=json_serial)
    elif tool_name == "create_excel":
        # Use the full stored rows, not whatever the LLM passes (which is truncated)
        stored_rows = app.config.pop("LAST_ROWS", [])
        rows_to_use = stored_rows if stored_rows else tool_input.get("rows", [])
        result = tool_create_excel(
            rows_to_use,
            tool_input.get("filename", "report.xlsx"),
        )
        if "base64" in result:
            app.config["LAST_EXCEL"] = result
            return f"Excel file created: {result['filename']} with {result['count']} rows."
        return str(result)
    return f"Unknown tool: {tool_name}"


# ── Agent loop ────────────────────────────────────────────────────────────────

def validate_sql_against_schema(sql: str, schema: str) -> list:
    """
    Returns a list of problem strings if the SQL references columns/tables
    not in the schema. Empty list means SQL looks valid.
    """
    import re
    problems = []
    if not schema:
        return problems

    # Parse schema into {table: [columns]}
    known = {}
    current_table = None
    for line in schema.splitlines():
        line = line.strip()
        if line.startswith("Table:"):
            current_table = line.replace("Table:", "").strip()
            known[current_table] = []
        elif line and current_table:
            col = line.split("(")[0].strip()
            known[current_table].append(col)

    known_tables = set(known.keys())
    known_cols = {col for cols in known.values() for col in cols}

    sql_lower = sql.lower()

    # Check tables mentioned in FROM / JOIN
    from_tables = re.findall(r'(?:from|join)\s+([a-z_][a-z0-9_]*)', sql_lower)
    for t in from_tables:
        if t not in known_tables:
            problems.append(f"Table '{t}' does not exist. Known tables: {', '.join(known_tables)}")

    # Check columns — flag anything that looks like a column name but isn't known
    # Use alias-aware check: col refs like "u.monthly_income" → check "monthly_income"
    col_refs = re.findall(r'[a-z_][a-z0-9_]*\.([a-z_][a-z0-9_]*)', sql_lower)
    for col in col_refs:
        if col not in known_cols and col not in ('id', 'count', 'sum', 'avg', 'max', 'min'):
            problems.append(f"Column '{col}' does not exist in any table. Check the schema.")

    return problems


def run_agent_step(messages: list, approved_sql: str = None) -> dict:
    if approved_sql:
        messages.append({
            "role": "user",
            "content": "Query approved. Please run it now using run_query tool. SQL: " + approved_sql,
        })

    full_messages = [{"role": "system", "content": build_system_prompt()}] + messages

    max_iterations = 10
    for _ in range(max_iterations):
        # Force present_query on first call (before approval)
        if not approved_sql:
            forced_choice = {"type": "function", "function": {"name": "present_query"}}
        else:
            forced_choice = "auto"

        response = get_llm_client().chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=full_messages,
            tools=TOOLS,
            tool_choice=forced_choice,
            max_tokens=2000,
            temperature=0.1,
        )

        choice = response.choices[0]
        msg = choice.message

        # Add assistant turn to history
        assistant_msg = {
            "role": "assistant",
            "content": msg.content or "",
        }
        if msg.tool_calls:
            assistant_msg["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in msg.tool_calls
            ]
        full_messages.append(assistant_msg)

        # LLM is done
        if choice.finish_reason == "stop" or not msg.tool_calls:
            excel = app.config.pop("LAST_EXCEL", None)
            return {
                "type": "done",
                "summary": msg.content or "",
                "excel": excel,
                "messages": full_messages[1:],
            }

        # LLM wants tools
        tool_results = []

        for tc in msg.tool_calls:
            tool_name = tc.function.name
            try:
                tool_input = json.loads(tc.function.arguments)
            except Exception:
                tool_input = {}

            # Approval gate — pause when LLM calls present_query
            if tool_name == "present_query":
                sql = tool_input.get("sql", "")
                explanation = tool_input.get("explanation", "Here is the query I generated:")

                # Validate SQL against actual schema
                schema = app.config.get("LAST_SCHEMA", "")
                problems = validate_sql_against_schema(sql, schema)

                if problems:
                    # Tell the model what it got wrong and force it to try again
                    problem_str = "\n".join(f"- {p}" for p in problems)
                    full_messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": (
                            f"SQL validation failed. Problems found:\n{problem_str}\n\n"
                            f"The actual schema is:\n{schema}\n\n"
                            f"Please rewrite the query using only the tables and columns above."
                        ),
                    })
                    # schema_fetched stays True so we force present_query again
                    break  # break inner for-tc loop, outer iteration will re-call with forced present_query
                else:
                    full_messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": "Query presented to user. Waiting for approval.",
                    })
                    return {
                        "type": "needs_approval",
                        "sql": sql,
                        "explanation": explanation,
                        "messages": full_messages[1:],
                    }

            # Safety: also block run_query if called without approval
            if tool_name == "run_query" and not approved_sql:
                sql = tool_input.get("sql", "")
                full_messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": "Query presented to user. Waiting for approval.",
                })
                return {
                    "type": "needs_approval",
                    "sql": sql,
                    "explanation": "Please approve this query before it runs.",
                    "messages": full_messages[1:],
                }

            result_str = dispatch_tool(tool_name, tool_input)
            tool_results.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result_str,
            })

        full_messages.extend(tool_results)

    return {"type": "error", "message": "Agent exceeded maximum iterations."}


# ── Flask endpoints ───────────────────────────────────────────────────────────

@app.route("/")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/agent/start", methods=["POST"])
def agent_start():
    body = request.get_json(silent=True) or {}
    scenario = body.get("scenario", "").strip()
    if not scenario:
        return jsonify({"error": "Missing 'scenario'"}), 400
    messages = [{"role": "user", "content": scenario}]
    try:
        result = run_agent_step(messages)
    except Exception as e:
        return jsonify({"type": "error", "message": str(e)}), 500
    return jsonify(result)


@app.route("/api/agent/approve", methods=["POST"])
def agent_approve():
    body = request.get_json(silent=True) or {}
    messages = body.get("messages", [])
    sql = body.get("sql", "").strip()
    if not sql:
        return jsonify({"error": "Missing 'sql'"}), 400
    try:
        result = run_agent_step(messages, approved_sql=sql)
    except Exception as e:
        return jsonify({"type": "error", "message": str(e)}), 500
    return jsonify(result)


@app.route("/query", methods=["POST"])
def run_query_legacy():
    data = request.get_json()
    sql_query = data.get("query")
    if not sql_query:
        return jsonify({"error": "No query provided"}), 400
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(sql_query)
        rows = cur.fetchall()
        columns = [desc[0] for desc in cur.description]
        result = [dict(zip(columns, row)) for row in rows]
        return jsonify({"result": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() in ("1", "true", "yes")
    app.run(host="0.0.0.0", port=port, debug=debug)
