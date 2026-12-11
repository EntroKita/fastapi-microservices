import secrets
import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import AnyHttpUrl, BaseModel

DATABASE = Path(__file__).resolve().parent / "data" / "shorturl.sqlite3"


class ShortenInput(BaseModel):
    url: AnyHttpUrl


class ShortenedLink(BaseModel):
    short_id: str
    short_url: str


class LinkInfo(BaseModel):
    short_id: str
    full_url: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DATABASE)) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS links (
                short_id TEXT PRIMARY KEY NOT NULL,
                full_url TEXT NOT NULL
            )
        """)
    yield


app = FastAPI(title="Short URL", lifespan=lifespan)


def get_full_url(short_id: str) -> str:
    with closing(sqlite3.connect(DATABASE)) as db:
        row = db.execute(
            "SELECT full_url FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Link not found")
    return row[0]


@app.post("/shorten", response_model=ShortenedLink, status_code=201)
def shorten(link: ShortenInput, request: Request):
    with closing(sqlite3.connect(DATABASE)) as db, db:
        while True:
            short_id = secrets.token_urlsafe(6)
            result = db.execute(
                "INSERT INTO links (short_id, full_url) VALUES (?, ?) "
                "ON CONFLICT(short_id) DO NOTHING",
                (short_id, str(link.url)),
            )
            if result.rowcount == 1:
                break
    return ShortenedLink(
        short_id=short_id,
        short_url=str(request.url_for("redirect_link", short_id=short_id)),
    )


@app.get("/stats/{short_id}", response_model=LinkInfo)
def link_info(short_id: str):
    return LinkInfo(short_id=short_id, full_url=get_full_url(short_id))


@app.get("/{short_id}", status_code=307, response_class=RedirectResponse)
def redirect_link(short_id: str):
    return RedirectResponse(get_full_url(short_id))
