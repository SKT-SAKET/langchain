import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import httpx
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from tools.sql_tools import get_database_schema, execute_sql_query

load_dotenv()

tools = [get_database_schema, execute_sql_query]

# Force IPv4 & disable HTTP/2 handshake issues on Windows
transport = httpx.HTTPTransport(local_address="0.0.0.0", retries=3)
custom_http_client = httpx.Client(transport=transport, timeout=30.0, http2=False)

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
    http_client=custom_http_client
).bind_tools(tools)

SYSTEM_PROMPT = """Tum ek Senior SQL & Business Intelligence Analyst Agent ho.
Rules:
1. Hamesha pehle `get_database_schema` call karke exact table aur column names dekho.
2. Uske baad user ke sawaal ka jawab nikalne ke liye valid SQLite `SELECT` query banao aur `execute_sql_query` call karo.
3. Agar tool se `SQL_EXECUTION_ERROR` ya `QUERY_SUCCESS_EMPTY` aaye, toh ghabrao mat—error padho, query sudharo, aur dobara call karo (max 3 retries).
4. Final answer crisp business insights aur numbers ke saath do."""

def analyst_node(state: MessagesState):
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    response = llm.invoke(messages)
    return {"messages": [response]}

workflow = StateGraph(MessagesState)
workflow.add_node("analyst", analyst_node)
workflow.add_node("tools", ToolNode(tools))

workflow.add_edge(START, "analyst")
workflow.add_conditional_edges("analyst", tools_condition)
workflow.add_edge("tools", "analyst")

sql_agent = workflow.compile()

from dotenv import load_dotenv

load_dotenv(override=True)

groq_key = os.getenv("GROQ_API_KEY", "").strip()
if not groq_key:
    raise ValueError("GROQ_API_KEY missing hai! .env file check karo.")

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=groq_key,
    temperature=0,
    http_client=custom_http_client
).bind_tools(tools)