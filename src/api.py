import re
from pathlib import Path
import duckdb
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = Path(__file__).resolve().parent.parent / "warehouse" / "tomato.duckdb"
app = FastAPI(title="Tomato Ads API")

FORBIDDEN_SQL = r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|ATTACH|COPY|PRAGMA)\b"


class AskRequest(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok", "db_exists": DB_PATH.exists()}


@app.post("/api/ask")
def ask(req: AskRequest):
    q = req.question.strip()
    if not q:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    sql = "SELECT COUNT(*) AS order_rows FROM fct_orders"
    if re.search(FORBIDDEN_SQL, sql, re.I):
        raise HTTPException(status_code=400, detail="Read-only SELECT queries only.")

    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        cur = con.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        con.close()

    return {"question": q, "sql": sql, "rows": rows, "answer": f"Rows: {rows}"}