"""The application: a todo list backed by PostgreSQL.

Routes:
    GET  /            list todos
    POST /add         create a todo
    POST /toggle/{id} flip a todo's done flag
    POST /delete/{id} remove a todo

Every query is wrapped so a datastore hiccup renders a degraded page rather
than a 500. ``/healthz`` is owned by the frame and reports the datastore's
real state; this module never defines it.
"""

from __future__ import annotations

import logging
from typing import Any

import psycopg
from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

log = logging.getLogger(__name__)

router = APIRouter()


async def _connect(request: Request) -> psycopg.AsyncConnection:
    """Open a connection to the injected PostgreSQL URL."""
    url = request.app.state.settings.database_url
    return await psycopg.AsyncConnection.connect(url)


async def _list_todos(request: Request) -> list[dict[str, Any]]:
    """Return all todos, newest first. Raises on failure; caller degrades."""
    async with await _connect(request) as conn, conn.cursor() as cur:
        await cur.execute(
            "SELECT id, title, done FROM todos ORDER BY done ASC, id DESC"
        )
        rows = await cur.fetchall()
    return [{"id": r[0], "title": r[1], "done": r[2]} for r in rows]


@router.get("/")
async def index(request: Request) -> Any:
    """Render the todo list, degrading to an empty list on a datastore error."""
    state = request.app.state
    todos: list[dict[str, Any]] = []
    error: str | None = None
    try:
        todos = await _list_todos(request)
    except Exception as exc:  # noqa: BLE001 - degrade, never 500
        log.exception("failed to list todos")
        error = f"Could not load todos: {type(exc).__name__}"
    return state.templates.TemplateResponse(
        request,
        "index.html",
        {
            "app_name": state.app_name,
            "user_intent": state.user_intent,
            "services": state.services,
            "todos": todos,
            "error": error,
        },
    )


@router.post("/add")
async def add(request: Request, title: str = Form(...)) -> RedirectResponse:
    """Create a todo and return to the list."""
    title = title.strip()
    if title:
        try:
            async with await _connect(request) as conn, conn.cursor() as cur:
                await cur.execute(
                    "INSERT INTO todos (title) VALUES (%s)", (title,)
                )
                await conn.commit()
        except Exception as exc:  # noqa: BLE001
            log.warning("failed to add todo: %s", exc)
    return RedirectResponse("/", status_code=303)


@router.post("/toggle/{todo_id}")
async def toggle(request: Request, todo_id: int) -> RedirectResponse:
    """Flip a todo's done flag."""
    try:
        async with await _connect(request) as conn, conn.cursor() as cur:
            await cur.execute(
                "UPDATE todos SET done = NOT done WHERE id = %s", (todo_id,)
            )
            await conn.commit()
    except Exception as exc:  # noqa: BLE001
        log.warning("failed to toggle todo %s: %s", todo_id, exc)
    return RedirectResponse("/", status_code=303)


@router.post("/delete/{todo_id}")
async def delete(request: Request, todo_id: int) -> RedirectResponse:
    """Remove a todo."""
    try:
        async with await _connect(request) as conn, conn.cursor() as cur:
            await cur.execute("DELETE FROM todos WHERE id = %s", (todo_id,))
            await conn.commit()
    except Exception as exc:  # noqa: BLE001
        log.warning("failed to delete todo %s: %s", todo_id, exc)
    return RedirectResponse("/", status_code=303)