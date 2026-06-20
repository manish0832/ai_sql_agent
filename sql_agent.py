
import os
import sys
import logging
from typing import TypedDict, Literal

from dotenv import load_dotenv
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_community.utilities import SQLDatabase

load_dotenv()


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger(__name__)



class Config:
    MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_HOST: str = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT: str = os.getenv("MYSQL_PORT", "3306")
    MYSQL_DATABASE: str = os.getenv("MYSQL_DATABASE", "company_db")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "2"))

    @classmethod
    def db_uri(cls) -> str:
        return (
            f"mysql+pymysql://{cls.MYSQL_USER}:{cls.MYSQL_PASSWORD}"
            f"@{cls.MYSQL_HOST}:{cls.MYSQL_PORT}/{cls.MYSQL_DATABASE}"
        )

    @classmethod
    def validate(cls) -> None:
        missing = []
        if not cls.MYSQL_PASSWORD:
            missing.append("MYSQL_PASSWORD")
        if not cls.OPENAI_API_KEY:
            missing.append("OPENAI_API_KEY")
        if missing:
            raise EnvironmentError(
                f"Missing required environment variables: {', '.join(missing)}\n"
                "Set them in a .env file or export them before running."
            )


def build_db(uri: str) -> SQLDatabase:
    try:
        db = SQLDatabase.from_uri(uri)
        log.info("Database connection established.")
        return db
    except Exception as e:
        log.error(f"Failed to connect to database: {e}")
        raise



def build_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=Config.OPENAI_MODEL,
        temperature=0,
        api_key=Config.OPENAI_API_KEY,
    )



class AgentState(TypedDict):
    question: str
    schema: str
    sql_query: str
    query_result: str
    final_answer: str
    error: str
    retry_count: int


def initial_state(question: str) -> AgentState:
    return AgentState(
        question=question,
        schema="",
        sql_query="",
        query_result="",
        final_answer="",
        error="",
        retry_count=0,
    )


# =========================
# HELPERS
# =========================

def strip_sql_fences(text: str) -> str:
    """Remove markdown code fences from LLM SQL output."""
    return (
        text
        .replace("```sql", "")
        .replace("```", "")
        .strip()
    )



def get_schema(state: AgentState, *, db: SQLDatabase) -> dict:
    log.info("Fetching database schema...")
    schema = db.get_table_info()
    return {"schema": schema}


def generate_sql(state: AgentState, *, llm: ChatOpenAI) -> dict:
    log.info("Generating SQL query...")

    prompt = f"""You are an expert SQL developer.

Database Schema:
{state['schema']}

Convert the following question into a single valid SQL statement.

Rules:
- Return ONLY the SQL statement.
- No markdown, no explanation, no comments.
- Use LIMIT 100 unless the user asks for all rows.
- Never use DROP, DELETE, TRUNCATE, or ALTER.

Question: {state['question']}"""

    response = llm.invoke(prompt)
    sql_query = strip_sql_fences(response.content)
    log.info(f"Generated SQL:\n{sql_query}")
    return {"sql_query": sql_query}

def execute_sql(state: AgentState, *, db: SQLDatabase) -> dict:
    log.info("Executing SQL query...")
    try:
        result = db.run(state["sql_query"])
        log.info("Query executed successfully.")
        return {"query_result": str(result), "error": ""}
    except Exception as e:
        log.warning(f"SQL execution failed: {e}")
        return {"query_result": "", "error": str(e)}


def fix_sql(state: AgentState, *, llm: ChatOpenAI) -> dict:
    retry = state.get("retry_count", 0) + 1
    log.info(f"Attempting SQL fix (retry {retry}/{Config.MAX_RETRIES})...")

    prompt = f"""The following SQL query failed.

Schema:
{state['schema']}

Failed SQL:
{state['sql_query']}

Error:
{state['error']}

Return ONLY the corrected SQL statement. No explanation."""

    response = llm.invoke(prompt)
    fixed_sql = strip_sql_fences(response.content)
    log.info(f"Fixed SQL:\n{fixed_sql}")
    return {"sql_query": fixed_sql, "retry_count": retry}


def generate_answer(state: AgentState, *, llm: ChatOpenAI) -> dict:
    log.info("Generating natural language answer...")

    prompt = f"""You are a helpful data analyst.

User Question: {state['question']}

SQL Query Used:
{state['sql_query']}

Query Result:
{state['query_result']}

Write a concise, business-friendly answer based on the result.
If the result is empty, say so clearly and suggest why."""

    response = llm.invoke(prompt)
    return {"final_answer": response.content}


def handle_max_retries(state: AgentState) -> dict:
    msg = (
        "I was unable to generate a valid SQL query after "
        f"{Config.MAX_RETRIES} attempts.\n\n"
        f"Last error: {state['error']}\n\n"
        "Please rephrase your question or check that the table/column names exist."
    )
    log.error("Max retries reached. Aborting.")
    return {"final_answer": msg}



def route_after_execution(
    state: AgentState,
) -> Literal["fix_sql", "generate_answer", "handle_max_retries"]:
    if not state.get("error"):
        return "generate_answer"
    if state.get("retry_count", 0) >= Config.MAX_RETRIES:
        return "handle_max_retries"
    return "fix_sql"



def build_graph(db: SQLDatabase, llm: ChatOpenAI) -> any:
    """Construct and compile the LangGraph agent."""

    # Bind db/llm into node functions via closures
    def _get_schema(s):    return get_schema(s, db=db)
    def _generate_sql(s):  return generate_sql(s, llm=llm)
    def _execute_sql(s):   return execute_sql(s, db=db)
    def _fix_sql(s):       return fix_sql(s, llm=llm)
    def _generate_answer(s): return generate_answer(s, llm=llm)

    graph = StateGraph(AgentState)

    graph.add_node("get_schema",        _get_schema)
    graph.add_node("generate_sql",      _generate_sql)
    graph.add_node("execute_sql",       _execute_sql)
    graph.add_node("fix_sql",           _fix_sql)
    graph.add_node("generate_answer",   _generate_answer)
    graph.add_node("handle_max_retries", handle_max_retries)

    graph.set_entry_point("get_schema")
    graph.add_edge("get_schema",    "generate_sql")
    graph.add_edge("generate_sql",  "execute_sql")

    graph.add_conditional_edges(
        "execute_sql",
        route_after_execution,
        {
            "fix_sql":            "fix_sql",
            "generate_answer":    "generate_answer",
            "handle_max_retries": "handle_max_retries",
        },
    )

    graph.add_edge("fix_sql",            "execute_sql")
    graph.add_edge("generate_answer",    END)
    graph.add_edge("handle_max_retries", END)

    return graph.compile()



def print_separator(char: str = "=", width: int = 60) -> None:
    print(char * width)


def run_cli(app) -> None:
    print_separator()
    print("  AI SQL Agent  |  LangGraph + MySQL")
    print_separator()
    print("Type your question in plain English. Type 'exit' to quit.\n")

    while True:
        try:
            question = input("Question: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye.")
            break

        if not question:
            continue

        if question.lower() in ("exit", "quit", "q"):
            print("Goodbye.")
            break

        try:
            result = app.invoke(initial_state(question))
        except Exception as e:
            log.error(f"Agent error: {e}")
            print(f"\n[Error] {e}\n")
            continue

        print_separator("-")
        print("SQL:")
        print(result["sql_query"])
        print_separator("-")
        print("Answer:")
        print(result["final_answer"])
        print_separator()



if __name__ == "__main__":
    try:
        Config.validate()
    except EnvironmentError as e:
        print(f"[Config Error] {e}")
        sys.exit(1)

    db  = build_db(Config.db_uri())
    llm = build_llm()
    app = build_graph(db, llm)

    run_cli(app)