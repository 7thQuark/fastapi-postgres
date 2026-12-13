import os
from contextlib import asynccontextmanager

import psycopg
from fastapi import Body, FastAPI, Response
from fastapi.responses import JSONResponse, PlainTextResponse
from psycopg.rows import dict_row


def get_db():
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "db"),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        row_factory=dict_row,
        autocommit=True,
    )


@asynccontextmanager
async def lifespan(app):
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id SERIAL PRIMARY KEY,
                title VARCHAR(255) NOT NULL
            )
        """)
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/", response_class=PlainTextResponse)
def home():
    return "Welcome to the FastAPI Application."


@app.get("/tasks")
def get_tasks():
    with get_db() as conn:
        return conn.execute("SELECT id, title FROM tasks ORDER BY id").fetchall()


@app.post("/tasks", status_code=201)
def add_task(data: dict = Body(default={})):
    title = data.get("title")
    if not title:
        return JSONResponse({"error": "title is required"}, status_code=400)
    with get_db() as conn:
        return conn.execute(
            "INSERT INTO tasks (title) VALUES (%s) RETURNING id, title", (title,)
        ).fetchone()


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    with get_db() as conn:
        conn.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
    return Response(status_code=204)
