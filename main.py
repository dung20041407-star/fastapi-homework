import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional, Annotated

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator, model_validator


DB_NAME = "todos.db"

def get_db():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

DbDep = Annotated[sqlite3.Connection, Depends(get_db)]

@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = sqlite3.connect(DB_NAME)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            completed BOOLEAN NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    print("Database ready")
    yield
    print("Shutting down")


app = FastAPI(lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TodoCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    completed: bool = False

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str):
        if not v.strip():
            raise ValueError("Title cannot be empty or spaces")
        return v

    @model_validator(mode="after")
    def check_completed(self):
        if self.completed and not self.description:
            raise ValueError("Description is required when completed is True")
        return self

class TodoUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1)
    description: Optional[str] = None
    completed: Optional[bool] = None

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: Optional[str]):
        if v is not None and not v.strip():
            raise ValueError("Title cannot be empty")
        return v

class TodoResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    completed: bool
    created_at: datetime

@app.get("/health/live")
async def health_live():
    return {"status": "alive"}

@app.get("/health/ready")
async def health_ready(db: DbDep):
    try:
        db.execute("SELECT 1")
        return {"status": "ready"}
    except:
        raise HTTPException(status_code=503, detail="DB not ready")


@app.post("/todos", response_model=TodoResponse, status_code=201)
def create_todo(todo: TodoCreate, db: DbDep):
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO todos (title, description, completed) VALUES (?, ?, ?)",
        (todo.title, todo.description, todo.completed)
    )
    db.commit()
    new_row = db.execute("SELECT * FROM todos WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return dict(new_row)

@app.get("/todos", response_model=List[TodoResponse])
def list_todos(db: DbDep):
    rows = db.execute("SELECT * FROM todos ORDER BY id").fetchall()
    return [dict(row) for row in rows]

@app.get("/todos/{todo_id}", response_model=TodoResponse)
def get_todo(todo_id: int, db: DbDep):
    row = db.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Todo not found")
    return dict(row)

@app.put("/todos/{todo_id}", response_model=TodoResponse)
def update_todo(todo_id: int, todo: TodoUpdate, db: DbDep):
    row = db.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Todo not found")
    updates = []
    values = []
    if todo.title is not None:
        updates.append("title = ?")
        values.append(todo.title)
    if todo.description is not None:
        updates.append("description = ?")
        values.append(todo.description)
    if todo.completed is not None:
        updates.append("completed = ?")
        values.append(todo.completed)
    if updates:
        values.append(todo_id)
        db.execute(f"UPDATE todos SET {', '.join(updates)} WHERE id = ?", values)
        db.commit()
    updated_row = db.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    return dict(updated_row)

@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int, db: DbDep):
    cursor = db.cursor()
    cursor.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Todo not found")
    db.commit()
    return None
