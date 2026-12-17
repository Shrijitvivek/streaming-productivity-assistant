# Quick start

```powershell
# Terminal 1
.\.venv\Scripts\python.exe preview_chunks.py
.\.venv\Scripts\python.exe stream_api.py
```

```powershell
# Terminal 2
.\.venv\Scripts\python.exe demo_stream.py calendar
.\.venv\Scripts\python.exe demo_stream.py email
.\.venv\Scripts\python.exe demo_stream.py task
.\.venv\Scripts\python.exe demo_stream.py history
.\.venv\Scripts\python.exe demo_stream.py replay "<run_id>"
```

## Teaching sequence

Use two terminals in `streaming_productivity_assistant/code`. See [README.md](README.md) for environment setup. Replace `<run_id>` with an ID shown by a completed demo or the history command.

1. Start with `preview_chunks.py`. Put `yield` and `async for` on screen. Ask learners to notice when the first word appears and when the full sentence finishes.
2. Run `calendar`. Point out that the POST returns HTTP 202 with an event ID and a run ID. The client then opens one WebSocket and prints text as it arrives.
3. Try `email` and `task`. Compare the suggested next steps. Show how the event type selects the advice.
4. Run `history` and find the full text in `output`. Use the same run ID with `replay` to show that saved chunks are available even when the worker has finished. Try an invented run ID to see the WebSocket `error` message.
5. Stop the server with Ctrl+C and restart it. Run `history` again to show that SQLite kept the data. If students stop the Python client during a live stream, replay its run ID to show that the worker can continue independently.

To start with a clean classroom history, stop the server and set aside `assistant.sqlite3`. Starting the server again creates the tables in a new file.
