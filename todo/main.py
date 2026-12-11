import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DATABASE = Path(__file__).resolve().parent / "data" / "todo.sqlite3"


class ItemInput(BaseModel):
    title: str
    description: str | None = None
    completed: bool = False


class Item(ItemInput):
    id: int


def connect():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return closing(db)


@asynccontextmanager
async def lifespan(app: FastAPI):
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL
            )
        """)
    yield


app = FastAPI(title="ToDo", lifespan=lifespan)


def require_item(row: sqlite3.Row | None) -> dict:
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return dict(row)


@app.post("/items", response_model=Item, status_code=201)
def create_item(item: ItemInput):
    with connect() as db, db:
        row = db.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?) RETURNING *",
            (item.title, item.description, item.completed),
        ).fetchone()
        return dict(row)


@app.get("/items", response_model=list[Item])
def list_items():
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT * FROM items ORDER BY id")]


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int):
    with connect() as db:
        row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        return require_item(row)


@app.put("/items/{item_id}", response_model=Item)
def update_item(item_id: int, item: ItemInput):
    with connect() as db, db:
        row = db.execute(
            "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ? RETURNING *",
            (item.title, item.description, item.completed, item_id),
        ).fetchone()
        return require_item(row)


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int):
    with connect() as db, db:
        result = db.execute("DELETE FROM items WHERE id = ?", (item_id,))
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Item not found")
