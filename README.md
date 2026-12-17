# Streaming Productivity Assistant

FastAPI accepts a calendar, email, or task event over HTTP. A worker generates text in chunks and saves the chunks in SQLite. A Python terminal client receives them over one WebSocket connection, and can later replay them from the saved run.

## Setup

Open PowerShell in `streaming_productivity_assistant/code`. Use Python 3.12. If you received the code without a local `.venv`, create it and install the requirements.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If `.env` is missing, create it with `Copy-Item .env.example .env`. Mock mode runs locally with the standard library's SQLite module and no API credentials. After starting the server, visit [API docs](http://127.0.0.1:8001/docs) to see the HTTP endpoints.

| File | Purpose |
| --- | --- |
| `preview_chunks.py` | Previews a mock stream without a server |
| `stream_api.py` | Accepts events, starts workers, and serves history and WebSockets |
| `demo_stream.py` | Sends an event, listens, lists history, or replays a run |
| `assistant.py` | Produces mock or optional model text chunks |
| `history.py` | Creates, reads, and updates the local SQLite database |

Use [trainer_guide.md](trainer_guide.md) to run the scripts and [student_guide.md](student_guide.md) to study the design. On macOS or Linux, create the environment with `python3.12 -m venv .venv` and use `./.venv/bin/python` in place of the PowerShell interpreter path.

## Optional live model stream

Install the optional SDK with `.\.venv\Scripts\python.exe -m pip install openai==2.44.0`. Set `ASSISTANT_MODE=openai` and provide your `OPENAI_API_KEY` in this lesson's local `.env`. Keep or edit `OPENAI_MODEL`, then restart `stream_api.py`. Live mode sends the sample event to OpenAI and can incur API charges. The local preview always uses mock mode. [OpenAI streaming guide](https://developers.openai.com/api/docs/guides/streaming-responses)
