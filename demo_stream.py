"""Submit a sample event, listen for WebSocket chunks, or inspect saved runs."""

import argparse
import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from websockets.exceptions import WebSocketException
from websockets.sync.client import connect

HTTP_URL = "http://127.0.0.1:8001"
WS_URL = "ws://127.0.0.1:8001"
# Small, realistic examples that avoid connecting to external services.
EXAMPLES = {
    "calendar": {"title": "Client review", "details": "Meet at 4 PM to review the agenda."},
    "email": {"title": "Budget approval", "details": "Finance needs a reply by Friday."},
    "task": {"title": "Publish onboarding notes", "details": "The first draft is due tomorrow."},
}


def call_api(path: str, payload: dict | None = None):
    """Make a GET or JSON POST request and read the API response."""

    body = None
    if payload is not None:
        # Supplying body bytes makes urllib send a POST. With no body, it sends a GET.
        body = json.dumps(payload).encode("utf-8")
    request = Request(HTTP_URL + path, data=body, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=5) as response:
        return response.status, json.load(response)


def display_stream(run_id: str):
    """Print WebSocket status, text chunks, and the final done or error message."""

    print(f"Listening on /ws/runs/{run_id}")
    with connect(f"{WS_URL}/ws/runs/{run_id}", open_timeout=5) as socket:
        while True:
            # recv waits for the server's next message. Every message is JSON text.
            message = json.loads(socket.recv(timeout=45))
            # Choose what to display from the type field, separate from the text itself.
            kind = message["type"]
            if kind == "chunk":
                print(message["content"], end="", flush=True)
            elif kind == "status":
                print(f"[{message['status']}]")
            elif kind == "done":
                print("\n[completed]")
                return
            elif kind == "error":
                print(f"\n[error] {message['content']}")
                return


def main():
    """Use a sample, find recent run IDs, or replay a chosen run."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=[*EXAMPLES, "history", "replay"])
    # nargs="?" makes the second argument optional. Only replay needs it.
    parser.add_argument("run_id", nargs="?")
    args = parser.parse_args()
    if (args.action == "replay") != (args.run_id is not None):
        parser.error("Supply a run ID only with the replay action.")

    try:
        if args.action == "history":
            _, runs = call_api("/api/runs")
            print(json.dumps(runs, indent=2))
        elif args.action == "replay":
            display_stream(args.run_id)
        else:
            # Copy the fields from the chosen example and add its event type.
            payload = {"event_type": args.action, **EXAMPLES[args.action]}
            status, reply = call_api("/api/trigger", payload)
            print(f"POST /api/trigger -> HTTP {status}\n{json.dumps(reply, indent=2)}")
            display_stream(reply["run_id"])
    except (URLError, OSError, WebSocketException) as error:
        raise SystemExit(f"Streaming demo could not finish. Check stream_api.py: {error}")


if __name__ == "__main__":
    main()
