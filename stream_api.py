"""Accept productivity events over HTTP and send assistant chunks over WebSocket."""

import asyncio
from contextlib import asynccontextmanager
import logging
from typing import Literal
from uuid import uuid4

import uvicorn
from fastapi import BackgroundTasks, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from assistant import MODE, stream_reply
from history import initialize_history, read_rows, write_rows

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Prepare the database before the server starts accepting connections."""

    initialize_history()
    # FastAPI serves requests between startup (above) and shutdown (below).
    yield


app = FastAPI(title="Classroom Streaming Assistant", lifespan=lifespan)


class ProductivityEvent(BaseModel):
    """Describe the JSON fields the event sender must provide."""

    # Literal lists the exact strings accepted for event_type.
    event_type: Literal["calendar", "email", "task"]
    title: str = Field(min_length=1, max_length=120)
    details: str = Field(min_length=1, max_length=500)


async def produce_reply(run_id: str, event: ProductivityEvent):
    """Save each incoming chunk, then save the whole reply or a failure."""

    chunks = []
    try:
        # Save progress so history and WebSocket viewers can see that work started.
        write_rows("UPDATE runs SET status = 'running' WHERE run_id = ?", (run_id,))
        async for chunk in stream_reply(event.event_type, event.title, event.details):
            chunks.append(chunk)
            # The count gives the first chunk sequence 1, the next sequence 2, and so on.
            write_rows("INSERT INTO chunks VALUES (?, ?, ?)", (run_id, len(chunks), chunk))

        # Join without a separator because the chunks already carry their own spacing.
        output = "".join(chunks)
        write_rows("UPDATE runs SET status = 'completed', output = ? WHERE run_id = ?",
                   (output, run_id))
    except Exception:
        # Keep any partial chunks for replay and show a generic error to the client.
        logger.exception("Assistant run %s failed", run_id)
        write_rows("UPDATE runs SET status = 'failed', error = ? WHERE run_id = ?",
                   ("The assistant could not finish this run.", run_id))


@app.get("/api/health")
def health():
    """Report that the API is listening and show which assistant mode it uses."""

    return {"status": "ok", "assistant_mode": MODE}


@app.post("/api/trigger", status_code=202)
async def trigger(event: ProductivityEvent, background_tasks: BackgroundTasks):
    """Save the submitted event, queue its worker, and return both IDs."""

    event_id = str(uuid4())
    run_id = str(uuid4())
    # Save the run first so its ID can be looked up as soon as the client receives it.
    write_rows(
        "INSERT INTO runs (run_id, event_id, event_type, title, details, status) "
        "VALUES (?, ?, ?, ?, ?, 'queued')",
        (run_id, event_id, event.event_type, event.title, event.details),
    )
    # The background task starts after FastAPI has sent the HTTP acknowledgement.
    background_tasks.add_task(produce_reply, run_id, event)
    return {"event_id": event_id, "run_id": run_id, "status": "queued"}


@app.get("/api/runs")
def list_runs():
    """Return up to 10 recent runs and their saved outputs."""

    return read_rows("SELECT * FROM runs ORDER BY rowid DESC LIMIT 15")


@app.get("/api/runs/{run_id}")
def get_run(run_id: str):
    """Look up one run for the history view or return HTTP 404."""

    rows = read_rows("SELECT * FROM runs WHERE run_id = ?", (run_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Run ID was not found.")
    return rows[0]


@app.websocket("/ws/runs/{run_id}")
async def watch_run(websocket: WebSocket, run_id: str):
    """Replay saved chunks in order, then push new chunks until the run ends."""

    # Accept the WebSocket handshake before sending any JSON.
    await websocket.accept()
    # Each connection tracks its own position. Zero means send from the beginning.
    last_sequence = 0
    last_status = None

    try:
        while True:
            # Read status first. A terminal status means all chunks are already saved.
            rows = read_rows("SELECT status, error FROM runs WHERE run_id = ?", (run_id,))
            if not rows:
                await websocket.send_json({"type": "error", "run_id": run_id,
                                           "content": "Run ID was not found."})
                break

            run = rows[0]
            status = run["status"]
            if status in ("queued", "running") and status != last_status:
                await websocket.send_json({"type": "status", "run_id": run_id, "status": status})
                last_status = status

            # The server checks SQLite for unseen rows. The client just listens.
            rows = read_rows(
                "SELECT sequence, content FROM chunks WHERE run_id = ? AND sequence > ? "
                "ORDER BY sequence",
                (run_id, last_sequence),
            )
            for chunk in rows:
                # **chunk adds the sequence and content fields from the database row.
                await websocket.send_json({"type": "chunk", "run_id": run_id, **chunk})
                last_sequence = chunk["sequence"]

            if status == "completed":
                await websocket.send_json({"type": "done", "run_id": run_id, "status": status})
                break
            if status == "failed":
                await websocket.send_json({"type": "error", "run_id": run_id,
                                           "status": status, "content": run["error"]})
                break

            # Yield to the worker while it generates and saves the next chunk.
            await asyncio.sleep(0.10)

        await websocket.close()
    except (WebSocketDisconnect, OSError):
        # The background worker owns the run and can finish even if a viewer leaves.
        return


if __name__ == "__main__":
    # This port lets both lesson servers run on the same computer at the same time.
    uvicorn.run(app, host="127.0.0.1", port=8001)
