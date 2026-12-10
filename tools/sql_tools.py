import sqlite3
import pandas as pd
from langchain_core.tools import tool

DB_PATH = "data/business.db"

def init_sample_db():
    """Ek realistic sample business database create karta hai."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sales (
        order_id INTEGER PRIMARY KEY,
        order_date TEXT,
        city TEXT,
        category TEXT,
        product_name TEXT,
        quantity INTEGER,
        unit_price REAL,
        revenue REAL
    )
    """)

    # Check if data already exists
    cursor.execute("SELECT COUNT(*) FROM sales")
    if cursor.fetchone()[0] == 0:
        sample_data = [
            (101, "2026-10-01", "Patna", "Electronics", "Wireless Earbuds", 15, 1999.0, 29985.0),
            (102, "2026-10-02", "Hyderabad", "Electronics", "Smart Watch", 10, 4500.0, 45000.0),
            (103, "2026-10-03", "Delhi", "Apparel", "Cotton Kurta", 25, 1200.0, 30000.0),
            (104, "2026-10-04", "Bengaluru", "Electronics", "Mechanical Keyboard", 8, 5500.0, 44000.0),
            (105, "2026-10-05", "Patna", "Healthcare", "BP Monitor", 12, 2200.0, 26400.0),
            (106, "2026-10-06", "Hyderabad", "Healthcare", "Glucometer Kit", 20, 1500.0, 30000.0),
            (107, "2026-10-07", "Mumbai", "Apparel", "Denim Jacket", 14, 3200.0, 44800.0),
            (108, "2026-10-08", "Bengaluru", "Healthcare", "Pulse Oximeter", 30, 900.0, 27000.0),
            (109, "2026-10-09", "Delhi", "Electronics", "USB-C Hub", 18, 1800.0, 32400.0),
            (110, "2026-10-10", "Hyderabad", "Electronics", "Wireless Earbuds", 22, 1999.0, 43978.0),
        ]
        cursor.executemany("INSERT INTO sales VALUES (?, ?, ?, ?, ?, ?, ?, ?)", sample_data)
        conn.commit()
    conn.close()

@tool
def get_database_schema() -> str:
    """Database ke sabhi tables, column names, aur sample rows return karta hai."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]

    schema_info = []
    for table in tables:
        cursor.execute(f"PRAGMA table_info({table});")
        cols = [f"{col[1]} ({col[2]})" for col in cursor.fetchall()]
        df_sample = pd.read_sql_query(f"SELECT * FROM {table} LIMIT 3;", conn)
        schema_info.append(
            f"Table: {table}\nColumns: {', '.join(cols)}\nSample Rows:\n{df_sample.to_string(index=False)}"
        )
    conn.close()
    return "\n\n".join(schema_info)

@tool
def execute_sql_query(query: str) -> str:
    """
    Read-only SQL SELECT query execute karta hai.
    Agar query galat ho toh SQL error return karta hai taaki agent khud fix kar sake.
    """
    cleaned = query.strip().lower()
    if not cleaned.startswith("select"):
        return "SECURITY ERROR: Sirf SELECT queries allowed hain."

    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query(query, conn)
        conn.close()
        if df.empty:
            return "QUERY_SUCCESS_EMPTY: Query chali par koi matching row nahi mili. Filter values (jaise city ya category spelling) check karo."
        return df.to_json(orient="records")
    except Exception as e:
        return f"SQL_EXECUTION_ERROR: {str(e)}. Apni SQL syntax aur column names fix karke dobara try karo."

import re

def load_uploaded_file_to_db(uploaded_file) -> str:
    """User ki uploaded CSV/Excel file ko SQLite table mein load karta hai."""
    if uploaded_file.name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)

    # Column names ko clean SQL-safe format mein badlo
    df.columns = [re.sub(r"\W+", "_", col.strip().lower()) for col in df.columns]
    table_name = re.sub(r"\W+", "_", uploaded_file.name.rsplit(".", 1)[0].lower())

    conn = sqlite3.connect(DB_PATH)
    df.to_sql(table_name, conn, if_exists="replace", index=False)
    conn.close()
    return table_name    