"""Live updates by long-poll: the Flutter app calls GET /live/wait?since=N in a loop.

Every successful change bumps `version`; waiting calls return at once. One API instance only
(the counter lives in memory) - the limitation is written in docs/DATABASE.md. The data itself is
always in PostgreSQL.
"""
import asyncio

version = 0


def bump() -> None:
    global version
    version += 1


async def wait_for_change(since: int, seconds: float = 15.0) -> int:
    waited = 0.0
    while version == since and waited < seconds:
        await asyncio.sleep(0.4)
        waited += 0.4
    return version
