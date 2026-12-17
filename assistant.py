"""Turn a productivity event into a sequence of short text chunks."""

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv

# Read lesson settings from the .env beside the scripts.
load_dotenv(Path(__file__).with_name(".env"))
MODE = os.getenv("ASSISTANT_MODE", "mock")


async def stream_mock(event_type: str, title: str, details: str):
    """Yield a predictable reply one word at a time so students can see streaming."""

    if event_type == "calendar":
        action = "Prepare two questions and confirm the agenda with the attendees."
    elif event_type == "email":
        action = "Draft a short reply confirming the request and your next step."
    else:
        action = "Break the task into smaller steps and confirm the due date."

    # Keep spaces with the words so concatenating the chunks recreates the reply.
    reply = f"{title}. Context: {details} Next step: {action}"
    for word in reply.split():
        # Await pauses this generator while other server work keeps running.
        await asyncio.sleep(0.10)
        # Yield sends one chunk now and resumes this function when asked for more.
        yield word + " "


async def stream_reply(event_type: str, title: str, details: str):
    """Yield output from the classroom mock or the optional OpenAI Responses API."""

    if MODE == "mock":
        # Forward the mock chunks one at a time.
        async for chunk in stream_mock(event_type, title, details):
            yield chunk
        return

    if MODE != "openai":
        raise ValueError("ASSISTANT_MODE must be mock or openai.")
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("Set OPENAI_API_KEY in the streaming lesson's .env.")

    # Only the optional live demo needs this package and network access.
    from openai import AsyncOpenAI

    # Each Responses API event has a type. Relay only text deltas to our own client.
    async with AsyncOpenAI(timeout=30, max_retries=0) as client:
        async with client.responses.stream(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            instructions="Summarize the event and suggest one practical next step.",
            input=f"Type: {event_type}\nTitle: {title}\nDetails: {details}",
            max_output_tokens=500,
        ) as stream:
            async for event in stream:
                if event.type == "response.output_text.delta":
                    yield event.delta
            # A stream can finish with an incomplete or failed response.
            response = await stream.get_final_response()
            if response.status != "completed":
                raise RuntimeError(f"Model response ended with status {response.status}.")
