import json
import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st
from langchain_core.messages import HumanMessage, ToolMessage
from tools.sql_tools import DB_PATH, init_sample_db, load_uploaded_file_to_db
from agent.graph import sql_agent

# 1. Page Configuration
st.set_page_config(
    page_title="InsightFlow AI | Autonomous BI & SQL Analyst",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_sample_db()

# 2. Custom Enterprise SaaS CSS
st.markdown("""
<style>
    /* Main container padding */
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 2rem;
    }
    /* Custom Hero Header */
    .hero-box {
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1.4rem 1.8rem;
        margin-bottom: 1.5rem;
    }
    .hero-title {
        font-size: 1.85rem;
        font-weight: 700;
        color: #F8FAFC;
        margin: 0;
    }
    .hero-subtitle {
        font-size: 0.95rem;
        color: #94A3B8;
        margin-top: 0.3rem;
    }
    /* KPI Metric Card Styling */
    div[data-testid="stMetric"] {
        background-color: #1E293B;
        border: 1px solid #334155;
        padding: 14px 18px;
        border-radius: 10px;
    }
    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        border-right: 1px solid #334155;
    }
</style>
""", unsafe_allow_html=True)

# Helper: Get live DB stats for top KPI bar
def get_db_stats():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [r[0] for r in cursor.fetchall()]
    total_rows = 0
    for t in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {t};")
        total_rows += cursor.fetchone()[0]
    conn.close()
    return tables, total_rows

# Initialize Chat History in Session State
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# 3. Sidebar: Data Source & Quick Prompts
with st.sidebar:
    st.markdown("### 🗄️ Data Workspace")
    uploaded_file = st.file_uploader(
        "Upload CSV / Excel Dataset",
        type=["csv", "xlsx"],
        help="Upload any structured business file to query it instantly."
    )
    if uploaded_file:
        new_table = load_uploaded_file_to_db(uploaded_file)
        st.success(f"Active Table: `{new_table}`")

    tables_list, total_records = get_db_stats()
    with st.expander("📋 Connected Tables", expanded=True):
        for tbl in tables_list:
            st.markdown(f"- `{tbl}`")

    st.divider()
    st.markdown("### ⚡ Sample Executive Queries")
    sample_prompts = [
        "City-wise total revenue aur total quantity compare karo.",
        "Kaunsi product category sabse zyada revenue generate kar rahi hai?",
        "Top 3 highest revenue orders ka breakdown dikhao.",
        "Payment mode ya region ke hisaab se performance summarize karo."
    ]
    selected_sample = None
    for idx, prompt_text in enumerate(sample_prompts):
        if st.button(prompt_text, key=f"sample_{idx}", use_container_width=True):
            selected_sample = prompt_text

    st.divider()
    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.chat_history = []
        st.rerun()

# 4. Top Hero Banner & Live KPI Strip
st.markdown("""
<div class="hero-box">
    <div class="hero-title">📊 InsightFlow AI — Autonomous SQL & BI Analyst</div>
    <div class="hero-subtitle">Ask complex business questions in plain English or Hinglish. Powered by LangGraph Self-Healing SQL Execution & Groq Llama-3.3-70B.</div>
</div>
""", unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Connected Tables", len(tables_list), "SQLite Engine")
k2.metric("Total Records Indexed", f"{total_records:,}", "Live Sync")
k3.metric("SQL Guardrail Mode", "Read-Only", "SELECT Enforced")
k4.metric("Self-Correction Loop", "Active", "Auto-Retry Enabled")

st.markdown("---")

# 5. Render Previous Conversation History
for idx, item in enumerate(st.session_state.chat_history):
    with st.chat_message("user"):
        st.markdown(item["question"])

    with st.chat_message("assistant"):
        # Collapsible SQL & Tool Trace
        with st.expander("🔍 View SQL Query & Agent Execution Trace", expanded=False):
            for step in item["steps"]:
                st.markdown(step)

        st.markdown(item["answer"])

        # Data Table + Interactive Multi-Tab Charts
        df = item.get("dataframe")
        if df is not None and not df.empty:
            tab_chart, tab_table = st.tabs(["📈 Interactive Visual", "📑 Data Table & Export"])

            with tab_chart:
                num_cols = df.select_dtypes(include="number").columns.tolist()
                cat_cols = df.select_dtypes(exclude="number").columns.tolist()

                if num_cols and cat_cols:
                    c_col1, c_col2, c_col3 = st.columns([1, 1, 1])
                    chart_type = c_col1.selectbox(
                        "Chart Type", ["Bar Chart", "Line Chart", "Pie Chart"], key=f"ctype_{idx}"
                    )
                    x_axis = c_col2.selectbox("X-Axis (Category)", cat_cols, key=f"x_{idx}")
                    y_axis = c_col3.selectbox("Y-Axis (Metric)", num_cols, key=f"y_{idx}")

                    if chart_type == "Bar Chart":
                        fig = px.bar(df, x=x_axis, y=y_axis, text_auto=True, template="plotly_dark", color=x_axis)
                    elif chart_type == "Line Chart":
                        fig = px.line(df, x=x_axis, y=y_axis, markers=True, template="plotly_dark")
                    else:
                        fig = px.pie(df, names=x_axis, values=y_axis, hole=0.4, template="plotly_dark")

                    fig.update_layout(margin=dict(l=20, r=20, t=30, b=20), height=380)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("Single metric returned — switch to the Data Table tab to inspect values.")

            with tab_table:
                st.dataframe(df, use_container_width=True)
                csv_bytes = df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="⬇️ Download Result as CSV",
                    data=csv_bytes,
                    file_name=f"query_result_{idx+1}.csv",
                    mime="text/csv",
                    key=f"dl_{idx}"
                )

# 6. Chat Input Box (Bottom Sticky Bar)
user_prompt = st.chat_input("Ask a question about your data (e.g., 'Region-wise profit aur revenue dikhao')...")
active_query = selected_sample or user_prompt

if active_query:
    with st.chat_message("user"):
        st.markdown(active_query)

    with st.chat_message("assistant"):
        steps_log = []
        latest_df = None

        with st.status("🧠 Agent analyzing schema & executing SQL...", expanded=True) as status:
            result = sql_agent.invoke({"messages": [HumanMessage(content=active_query)]})

            for msg in result["messages"]:
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tc in msg.tool_calls:
                        if tc["name"] == "get_database_schema":
                            log_entry = "**Step:** Inspected database schema & sample rows."
                            st.write(log_entry)
                            steps_log.append(log_entry)
                        elif tc["name"] == "execute_sql_query":
                            sql_code = tc["args"].get("query", "")
                            log_entry = f"**Generated SQL:**\n```sql\n{sql_code}\n```"
                            st.markdown(log_entry)
                            steps_log.append(log_entry)

                elif isinstance(msg, ToolMessage) and msg.name == "execute_sql_query":
                    if msg.content.startswith("SQL_EXECUTION_ERROR") or msg.content.startswith("QUERY_SUCCESS_EMPTY"):
                        warn_entry = f"⚠️ **Self-Correction Triggered:** `{msg.content}`"
                        st.warning(warn_entry)
                        steps_log.append(warn_entry)
                    elif msg.content.startswith("["):
                        try:
                            latest_df = pd.DataFrame(json.loads(msg.content))
                            ok_entry = f"✅ **Query Succeeded:** Retrieved `{len(latest_df)}` rows."
                            st.write(ok_entry)
                            steps_log.append(ok_entry)
                        except Exception:
                            pass

            status.update(label="Analysis Complete", state="complete", expanded=False)

        final_answer = result["messages"][-1].content
        st.markdown(final_answer)

        # Save turn to session history & rerun so interactive chart controls bind cleanly
        st.session_state.chat_history.append({
            "question": active_query,
            "steps": steps_log,
            "answer": final_answer,
            "dataframe": latest_df
        })
        st.rerun()