# FastAPI + PostgreSQL with Docker Compose

[← Back to all guides: It Works On My Container](https://github.com/7thQuark/it-works-on-my-container)

Build a small task API: add, list and delete tasks, stored in PostgreSQL. Docker runs both the app and the database, so you only need Docker installed.

**You'll end up with:**

```
fastapi-postgres/
├── app.py               # the FastAPI app
├── requirements.txt     # Python packages
├── Dockerfile           # how to build the app image
├── docker-compose.yml   # runs the app + database together
├── .env                 # your passwords (never commit this)
└── .gitignore
```

## 1. Make the project folder

```bash
mkdir fastapi-postgres && cd fastapi-postgres
```

## 2. Python packages

FastAPI is the web framework, uvicorn runs it, psycopg talks to PostgreSQL.

Copy into **`requirements.txt`**:

```
fastapi
uvicorn
psycopg[binary]
```

## 3. The app

Connects to the database, creates a `tasks` table on start-up, and serves four routes.

Copy into **`app.py`**:

```python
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
```

## 4. Routes

| Route | Does |
|---|---|
| `GET /` | Welcome message |
| `GET /tasks` | List all tasks |
| `POST /tasks` | Add a task: `{"title": "..."}` |
| `DELETE /tasks/<id>` | Delete a task |

## 5. The Dockerfile

Builds an image with Python, your packages and your code.

Copy into **`Dockerfile`**:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 6. Docker Compose

Runs two containers: `db` (PostgreSQL 16) and `web` (your app). The app waits for the database healthcheck, and is reachable on port **8001**.

Copy into **`docker-compose.yml`**:

```yaml
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_DB: ${DB_NAME}
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - db_data:/var/lib/postgresql/data   # keeps the data when containers are recreated
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER} -d ${DB_NAME}"]
      interval: 3s
      timeout: 3s
      retries: 20

  web:
    build: .
    ports:
      - "8001:8000"
    environment:
      DB_HOST: db
      DB_NAME: ${DB_NAME}
      DB_USER: ${DB_USER}
      DB_PASSWORD: ${DB_PASSWORD}
    depends_on:
      db:
        condition: service_healthy   # wait until Postgres accepts connections
    restart: on-failure

volumes:
  db_data:
```

## 7. Passwords

Compose reads these from `.env`. Pick your own values.

Copy into **`.env`**:

```
DB_NAME=tasks
DB_USER=app
DB_PASSWORD=change-me
```

Keep it out of git. Copy into **`.gitignore`**:

```
.env
__pycache__/
```

> This repo ships `.env.example` instead. Start with `cp .env.example .env`.

## 8. Run it

```bash
docker compose up --build
```

Wait for `Application startup complete`, then open <http://localhost:8001>.

## 9. Try it

```bash
# add a task
curl -X POST localhost:8001/tasks -H "Content-Type: application/json" -d '{"title":"Buy milk"}'

# list tasks
curl localhost:8001/tasks

# delete a task (use the id from the list)
curl -X DELETE localhost:8001/tasks/1

# FastAPI also gives you free, interactive docs:
#   http://localhost:8001/docs
```

## Stop and clean up

| Command | Does |
|---|---|
| `Ctrl+C` | Stop |
| `docker compose down` | Remove containers (data kept) |
| `docker compose down -v` | Remove containers **and** the database data |
