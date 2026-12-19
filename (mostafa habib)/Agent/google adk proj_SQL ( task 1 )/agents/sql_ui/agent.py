"""
Web-UI version (adk web) of sql_fixer.py
----------------------------------------
Same agents/tools as sql_fixer.py. The only additions are the
before_agent_callback (seeds the session state, because in the UI there is no
code that creates the session for us) and the root_agent export.

Original description:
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
        retry_options=types.HttpRetryOptions(
            attempts=8,
            initial_delay=3,
            max_delay=60,
            http_status_codes=[429, 500, 503, 504],
        )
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

def seed_state(callback_context):
    """Runs once before the pipeline starts (replaces create_session(state=...)).

    - schema / question get default values the first time.
    - If the user pastes a query containing SELECT in the chat box, it is used
      as the broken draft; otherwise the built-in BROKEN_SQL is used.
    - Old feedback is cleared so a second run in the same chat starts fresh.
    """
    state = callback_context.state
    state["schema"] = SCHEMA
    state["question"] = QUESTION

    user_text = ""
    if callback_context.user_content and callback_context.user_content.parts:
        user_text = (callback_context.user_content.parts[0].text or "").strip()
    state["draft_sql"] = user_text if "select" in user_text.lower() else BROKEN_SQL

    state["sql_feedback"] = ""
    return None  # None = continue normally


# adk web looks for a variable named exactly `root_agent`
root_agent = SequentialAgent(
    name="RootAgent",
    sub_agents=[fix_loop, report_agent],
    before_agent_callback=seed_state,
)
