@"
# 📊 InsightFlow AI — Autonomous Self-Correcting SQL & BI Analyst Agent

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://langchain-dsh3gbn5gf9dkmx5kxpug2.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-orange.svg)](https://github.com/langchain-ai/langgraph)

**🌐 Live Demo:** [https://langchain-dsh3gbn5gf9dkmx5kxpug2.streamlit.app/](https://langchain-dsh3gbn5gf9dkmx5kxpug2.streamlit.app/)

An **Agentic AI Business Intelligence (BI) & SQL Analyst** built with **LangGraph**, **Groq**, **SQLite**, and **Streamlit**. Instead of acting as a brittle single-shot text-to-SQL wrapper, this agent inspects database schemas dynamically, executes read-only SQL queries, diagnoses syntax or empty-result errors, rewrites queries autonomously, and renders interactive visualizations.

---

## 🚀 Key Capabilities

* **Cyclic Agentic Workflow (LangGraph):** Uses a stateful ``Reason → Act → Observe → Retry`` graph (``StateGraph``) to plan tool calls and recover from execution failures without crashing.
* **Self-Healing SQL Execution:** Automatically detects SQLite syntax errors, invalid column references, or empty result sets (``QUERY_SUCCESS_EMPTY``) and rewrites queries using live schema feedback.
* **Read-Only Security Guardrails:** Blocks destructive SQL statements (``DROP``, ``DELETE``, ``UPDATE``, ``INSERT``, ``ALTER``) at the tool execution layer—enforcing strict ``SELECT``-only access.
* **Instant CSV & Excel Ingestion:** Upload any ``.csv`` or ``.xlsx`` file from the sidebar to automatically sanitize column headers, load data into SQLite, and query it immediately.
* **Interactive BI Dashboard:** Displays live database KPIs, collapsible SQL execution audit traces, multi-tab **Plotly** charts (Bar, Line, Pie/Donut), and one-click CSV result exports.

---

## 🏗️ System Architecture

````text
User Query (Natural Language)
       │
       ▼
┌─────────────────────┐
│   Analyst Node      │ ◄── System Rules + Schema Context
│  (Groq LLM + Tools) │
└─────────┬───────────┘
          │ Tool Call Decision (tools_condition)
          ▼
┌─────────────────────┐
│    Tool Node        │
│ 1. get_schema()     │
│ 2. execute_sql()    │ ──► Enforces SELECT-only Guardrail
└─────────┬───────────┘
          │
          ├──► SQL Error / 0 Rows ──► Loops back to Analyst Node (Self-Correction)
          │
          └──► Valid Data Returned ──► Executive Summary + Interactive Plotly Charts
