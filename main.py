from fastapi import FastAPI, APIRouter, HTTPException
from pydantic import BaseModel
import os, psycopg2, psycopg2.extras

app = FastAPI()
api = APIRouter()

def get_conn():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        dbname=os.getenv("DB_NAME", "appdb"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        sslmode="require",
    )

@api.get("/healthz")
def healthz():
    return {"ok": True}

@api.get("/db-ping")
def db_ping():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1")
        return {"db": "ok", "result": cur.fetchone()[0]}

# ---- Task Manager ----
class TaskIn(BaseModel):
    title: str

@api.get("/tasks")
def list_tasks():
    with get_conn() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SELECT id, title, done, created_at FROM tasks ORDER BY created_at DESC")
        return cur.fetchall()

@api.post("/tasks")
def create_task(t: TaskIn):
    with get_conn() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("INSERT INTO tasks (title) VALUES (%s) RETURNING id, title, done, created_at", (t.title,))
        return cur.fetchone()

@api.post("/tasks/{task_id}/toggle")
def toggle_task(task_id: int):
    with get_conn() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("UPDATE tasks SET done = NOT done WHERE id=%s RETURNING id, title, done, created_at", (task_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Task not found")
        return row

@api.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM tasks WHERE id=%s", (task_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Task not found")
        return {"deleted": True}

app.include_router(api, prefix="/api")
