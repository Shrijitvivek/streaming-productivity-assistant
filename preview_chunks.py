"""Run the mock assistant by itself to see what an async generator yields."""

import asyncio

from assistant import stream_mock


async def main():
    """Print each piece of one short calendar reply as it is produced."""

    async for chunk in stream_mock("calendar", "Client review", "Time: 4 PM."):
        # end="" keeps all text on one line. flush=True shows each piece immediately.
        print(chunk, end="", flush=True)
    print()


if __name__ == "__main__":
    # asyncio.run provides the event loop for main and the mock generator.
    asyncio.run(main())
