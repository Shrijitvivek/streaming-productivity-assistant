# Student guide · Streaming Productivity Assistant

In the webhook lesson, a trigger returns a job ID and the client asks again for progress. Here, an HTTP request still starts the job. The client then listens over a WebSocket, a connection that stays open so the server can send updates whenever new text arrives. A chunk is a piece of the response. The mock produces word-sized chunks. A model can produce text fragments of different sizes.

## High-level design

```text
Terminal client -- POST /api/trigger --> FastAPI -- start worker --> assistant
Terminal client <-- 202 + run ID ------- FastAPI                       |
                                                                       v
Terminal client <-- WebSocket chunks --- FastAPI <--- ordered rows --- SQLite
Terminal client -- GET /api/runs -----> FastAPI <--- saved outputs --- SQLite
```

The event describes what happened. The run tracks one attempt to respond to it. This demo creates one run per event and stores both IDs in the `runs` table. The separate `chunks` table stores each text fragment and its position in that run. Returning the IDs quickly lets the client connect while the worker builds an answer.

Each WebSocket message is a JSON object with a `type`.

| Type | What the client does |
| --- | --- |
| `status` | Prints a change such as `running` |
| `chunk` | Appends `content` to the current text, in `sequence` order |
| `done` | Prints completed and exits the loop |
| `error` | Prints a readable error and exits the loop |

## `preview_chunks.py`

Run this file first. It shows the same streaming idea as the full application with a single local generator and no HTTP connection.

| Function | What it does |
| --- | --- |
| `main` | Loops over `stream_mock` for a sample calendar event and immediately prints each chunk |

`asyncio.run` creates the event loop. `async for` requests each new piece of text as it becomes available. `flush=True` lets you see the text even though the line has yet to end.

## `assistant.py`

This is the text producer. Both the local preview and the mock API worker use the same generator.

| Function | What it does |
| --- | --- |
| `stream_mock` | Chooses advice by event type, builds a reply, then waits briefly and yields one word plus a space at a time |
| `stream_reply` | Forwards mock chunks or, in optional live mode, requests Responses API events, yields text deltas, and checks whether the model completed |

`yield` sends one value out and pauses the function until the next request for a value. `await` pauses an asynchronous task during I/O or a delay so other tasks can run. In live mode the model SDK reads server-sent events from the model API. The FastAPI app sends the resulting text to its own client as WebSocket JSON. [OpenAI streaming guide](https://developers.openai.com/api/docs/guides/streaming-responses)

## `history.py`

This file handles SQLite access. On the first server start, SQLite creates `assistant.sqlite3` alongside the scripts.

| Function | What it does |
| --- | --- |
| `initialize_history` | Creates the tables if needed and marks interrupted runs from a previous server session as failed |
| `read_rows` | Runs a SELECT and returns rows as dictionaries whose keys are column names |
| `write_rows` | Runs an INSERT or UPDATE and commits the change to disk |

The SQL `?` placeholders tell SQLite where separate parameter values go. `closing` closes the connection after each short query or update. The `chunks` primary key pairs the run ID and sequence so each position is unique within a run.

## `stream_api.py`

Run this file to start FastAPI on port 8001. The `ProductivityEvent` model declares the allowed types and requires a short title and details. The HTTP routes return JSON. The WebSocket route sends several JSON messages over one connection.

| Function | What it does |
| --- | --- |
| `lifespan` | Sets up SQLite before FastAPI accepts requests |
| `health` | Reports the API status and configured assistant mode |
| `trigger` | Saves a queued event and run, schedules the worker, and returns both IDs with HTTP 202 |
| `produce_reply` | Iterates through text chunks, saves each with a sequence number, and records either the complete reply or a failure |
| `list_runs` | Reads the ten most recent runs for history |
| `get_run` | Reads one run or returns HTTP 404 if the ID is unknown |
| `watch_run` | Accepts a WebSocket for one run, reads unseen chunks in order, and sends them before the terminal `done` or `error` message |

The streaming route reads SQLite about every tenth of a second while the run is active. Its `last_sequence` remembers the most recent chunk sent on that connection. A new connection starts at zero, so it replays every saved chunk. This keeps the database and the WebSocket route small enough to follow in class. A disconnected client can reconnect with the same run ID because the worker runs independently. [FastAPI WebSocket documentation](https://fastapi.tiangolo.com/advanced/websockets/)

## `demo_stream.py`

Run this as the terminal client. It has sample inputs for calendar, email, and task events, plus history and replay commands.

| Function | What it does |
| --- | --- |
| `call_api` | Makes an HTTP GET or POST and reads the JSON response |
| `display_stream` | Opens a WebSocket for a run ID, reads one message at a time, prints chunks as they arrive, and stops at done or error |
| `main` | Chooses a sample, lists saved runs, or replays a specified run ID based on the command-line arguments |

Run `calendar` and look for the run ID in the acknowledgement. Use that ID with `replay`, then use `history` to find the complete output in SQLite. Change the example details in `EXAMPLES`, rerun the event, and compare the two saved runs.
