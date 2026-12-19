"""
SQL Self-Healing Agent  (Google ADK)
====================================
Pipeline:

    RootAgent (SequentialAgent)
    |-- FixLoop (LoopAgent, max 4 rounds)
    |     |-- SQLWriterAgent   : rewrites the broken SQL  -> state["current_sql"]
    |     `-- ValidatorAgent   : RUNS the SQL on a real SQLite DB (tool),
    |                            then approves (exit_loop) or sends feedback
    `-- ReportAgent            : writes a Markdown report -> state["report"]

Difference from a "pure LLM review" pipeline: the validator is GROUNDED.
It does not just *opine* about the code, it executes it and sees the real
database error / real rows.
"""

import asyncio
import json
import os
import re
import sqlite3
import warnings
import logging
logging.basicConfig(level=logging.INFO)

warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)

from dotenv import load_dotenv

load_dotenv()

from google.adk.agents import LlmAgent, LoopAgent, SequentialAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import ToolContext
from google.genai import types

MODEL = os.getenv("ADK_MODEL", "gemini-3.1-flash-lite")
APP_NAME = "sql_self_healing"

RETRY_CONFIG = types.GenerateContentConfig(
    http_options=types.HttpOptions(
        timeout=60_000,  # 60 ثانية بالـ milliseconds
        retry_options=types.HttpRetryOptions(
            attempts=4,
            initial_delay=3,
            max_delay=30,
            http_status_codes=[429, 500, 503, 504],
        ),
    )
)
# --------------------------------------------------------------------------
# 1) The task: a question + a broken draft written by a "junior developer"
# --------------------------------------------------------------------------
SCHEMA = """Tables (SQLite):
  students(id INTEGER, name TEXT, major TEXT)
  courses(id INTEGER, title TEXT, credits INTEGER)
  enrollments(student_id INTEGER, course_id INTEGER, grade INTEGER)
Relations: enrollments.student_id -> students.id, enrollments.course_id -> courses.id"""

QUESTION = (
    "Show the top 3 courses by average grade. Only include courses that have "
    "at least 2 enrolled students. Return: course title, average grade "
    "rounded to 1 decimal place, and the number of students, "
    "best average first."
)

BROKEN_SQL = """
SELECT course_name, AVG(score) AS avg_grade
FROM enrollment e JOIN course c ON e.course = c.id
GROUP BY course_name
ORDER BY avg_grade
"""

# --------------------------------------------------------------------------
# 2) A real in-memory database (so the validator can really execute SQL)
# --------------------------------------------------------------------------
_DB = sqlite3.connect(":memory:", check_same_thread=False)
_DB.executescript(
    """
    CREATE TABLE students(id INTEGER PRIMARY KEY, name TEXT, major TEXT);
    CREATE TABLE courses(id INTEGER PRIMARY KEY, title TEXT, credits INTEGER);
    CREATE TABLE enrollments(student_id INTEGER, course_id INTEGER, grade INTEGER);

    INSERT INTO students VALUES (1,'Ali','CS'),(2,'Sara','CS'),(3,'Omar','Math'),
                                (4,'Nour','Physics'),(5,'Hana','Math');
    INSERT INTO courses VALUES (1,'Algorithms',3),(2,'Databases',3),
                               (3,'Linear Algebra',4),(4,'Quantum Mechanics',4),
                               (5,'Art History',2);
    INSERT INTO enrollments VALUES
        (1,1,88),(2,1,92),(3,1,75),      -- Algorithms     avg 85.0 (3 students)
        (1,2,95),(2,2,90),               -- Databases      avg 92.5 (2 students)
        (3,3,70),(5,3,80),(4,3,65),      -- Linear Algebra avg 71.7 (3 students)
        (4,4,99),                        -- Quantum Mech.  avg 99.0 (ONE student -> trap!)
        (5,5,60),(3,5,50);               -- Art History    avg 55.0 (2 students)
    """
)

_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|replace|vacuum)\b",
    re.IGNORECASE,
)


def _clean_sql(text: str) -> str:
    """Remove ```sql fences and surrounding whitespace / trailing semicolon."""
    text = text.strip()
    match = re.search(r"```(?:sql)?\s*\n(.*?)```", text, re.DOTALL)
    return (match.group(1) if match else text).strip().rstrip(";").strip()


def execute_select(sql: str) -> dict:
    """Run ONE read-only SELECT on the demo DB. Never raises: returns a dict."""
    sql = _clean_sql(sql)
    if not sql.lower().startswith("select"):
        return {"status": "error", "error": "Only a single SELECT statement is allowed."}
    if ";" in sql or _FORBIDDEN.search(sql):
        return {"status": "error", "error": "Forbidden keyword or multiple statements."}
    try:
        cur = _DB.execute(sql)
        rows = cur.fetchmany(20)
        columns = [d[0] for d in cur.description]
        return {
            "status": "success",
            "columns": columns,
            "rows": [list(r) for r in rows],
            "row_count": len(rows),
        }
    except sqlite3.Error as e:
        return {"status": "error", "error": f"{type(e).__name__}: {e}"}


# --------------------------------------------------------------------------
# 3) Tools (plain Python functions -> ADK turns them into function-calling tools)
# --------------------------------------------------------------------------
def run_sql(sql: str, tool_context: ToolContext) -> dict:
    """Execute a SELECT query on the real database and return the rows or the error.

    Args:
        sql: The exact SQL query to execute.
    """
    result = execute_select(sql)
    # Tools can WRITE to the shared session state too (used later by ReportAgent).
    tool_context.state["last_result"] = json.dumps(result)
    return result


def exit_loop(tool_context: ToolContext) -> dict:
    """Call this ONLY when the query runs correctly and answers the question."""
    tool_context.actions.escalate = True  # tells the LoopAgent to stop
    return {"status": "approved"}


# --------------------------------------------------------------------------
# 4) Agents
# --------------------------------------------------------------------------
writer_agent = LlmAgent(
    name="SQLWriterAgent",
    model=MODEL,
    instruction="""You are an expert SQL developer (SQLite dialect).
Fix and rewrite the draft query so it correctly answers the question.

Database schema (use EXACTLY these table and column names):
{schema}

Question:
{question}

Original broken draft:
{draft_sql}

Feedback from the validator in the previous round (if any):
{sql_feedback?}

If there is feedback, fix EVERY problem mentioned.
Output ONLY the SQL query, no explanation, no markdown.""",
    generate_content_config=RETRY_CONFIG,
    output_key="current_sql",  # the answer is saved into state["current_sql"]
)

validator_agent = LlmAgent(
    name="ValidatorAgent",
    model=MODEL,
    instruction="""You are a strict SQL reviewer. You must TEST the query, not guess.

Question the query must answer:
{question}

Candidate query:
{current_sql}

Step 1: ALWAYS call the `run_sql` tool with the exact candidate query.
Step 2: Look at the tool result and check ALL of these:
  1. The query executed without an error.
  2. It filters out courses with fewer than 2 students (every returned row must
     have a student count >= 2).
  3. It returns at most 3 rows, sorted by average grade from highest to lowest.
  4. Columns are: course title, average grade rounded to 1 decimal, student count.

- If ANY check fails: reply with "RETRY:" followed by a numbered list of the
  specific problems (quote the database error if there is one) and how to fix
  them. Do NOT call exit_loop.
- Only if ALL checks pass: call the `exit_loop` tool, then reply "APPROVED".""",
    tools=[run_sql, exit_loop],
    generate_content_config=RETRY_CONFIG,
    output_key="sql_feedback",
)

fix_loop = LoopAgent(
    name="FixLoop",
    sub_agents=[writer_agent, validator_agent],
    max_iterations=4,
)

report_agent = LlmAgent(
    name="ReportAgent",
    model=MODEL,
    instruction="""Write a short Markdown report about the final approved SQL query.
Include: title, the original question, the final query in a ```sql block,
a clause-by-clause explanation (JOIN, GROUP BY, HAVING, ORDER BY, LIMIT),
the result table, and one sentence on why the original draft was wrong.

Question: {question}
Original broken draft: {draft_sql}
Final query: {current_sql}
Execution result (JSON): {last_result?}""",
    generate_content_config=RETRY_CONFIG,
    output_key="report",
)

root_agent = SequentialAgent(
    name="RootAgent",
    sub_agents=[fix_loop, report_agent],
)


# --------------------------------------------------------------------------
# 5) Runner
# --------------------------------------------------------------------------
def print_table(result: dict) -> None:
    cols, rows = result["columns"], result["rows"]
    widths = [max(len(str(x)) for x in [c] + [r[i] for r in rows]) for i, c in enumerate(cols)]
    line = " | ".join(str(c).ljust(w) for c, w in zip(cols, widths))
    print(line)
    print("-" * len(line))
    for r in rows:
        print(" | ".join(str(v).ljust(w) for v, w in zip(r, widths)))


async def main() -> None:
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id="user",
        session_id="s1",
        state={"schema": SCHEMA, "question": QUESTION, "draft_sql": BROKEN_SQL},
    )
    runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=session_service)

    message = types.Content(role="user", parts=[types.Part(text="Fix the SQL query.")])

    round_no = 0
    async for event in runner.run_async(user_id="user", session_id="s1", new_message=message):
        # Show tool activity: this is the "grounded" part of the validator.
        for call in event.get_function_calls():
            print(f"   [tool call] {call.name}")
        for resp in event.get_function_responses():
            data = resp.response or {}
            if resp.name == "run_sql":
                if data.get("status") == "success":
                    print(f"   [tool result] run_sql OK -> {data['row_count']} row(s)")
                else:
                    print(f"   [tool result] run_sql ERROR -> {data.get('error')}")

        text = ""
        if event.content and event.content.parts:
            text = (event.content.parts[0].text or "").strip()

        if event.author == "SQLWriterAgent" and text:
            round_no += 1
            print(f"\n--- Round {round_no}: SQLWriterAgent wrote a query ---")
            print(_clean_sql(text))
        elif event.author == "ValidatorAgent" and text:
            status = "RETRY" if text.upper().startswith("RETRY") else "APPROVED"
            print(f"--- Round {round_no}: ValidatorAgent -> {status} ---")
            print(text[:500])
        elif event.author == "ReportAgent" and text:
            print("\n--- ReportAgent wrote the report ---")

    session = await session_service.get_session(
        app_name=APP_NAME, user_id="user", session_id="s1"
    )
    final_sql = _clean_sql(session.state.get("current_sql", ""))
    report = session.state.get("report", "")

    # Independent final check (the pipeline's own safety net, like a unit test).
    print("\n===== FINAL SQL =====\n")
    print(final_sql)
    check = execute_select(final_sql)
    if check["status"] == "success":
        print("\n[OK] final query executes. Result:\n")
        print_table(check)
    else:
        print(f"\n[WARNING] final query still fails: {check['error']}")

    with open("final_query.sql", "w", encoding="utf-8") as f:
        f.write(final_sql + "\n")
    with open("README_generated.md", "w", encoding="utf-8") as f:
        f.write(report)
    print("\nSaved: final_query.sql , README_generated.md")


if __name__ == "__main__":
    asyncio.run(main())
