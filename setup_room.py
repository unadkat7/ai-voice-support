"""Create a room on the local LiveKit server and print a browser join token."""

import argparse
import asyncio

from voice_agent.livekit_room import create_room, local_settings, participant_token


async def main(room: str, identity: str) -> None:
    await create_room(room)
    url, _, _ = local_settings()
    print(f"Room: {room}")
    print(f"Server: {url}")
    print(f"Browser token: {participant_token(room, identity)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--room", default="voice-support-dev")
    parser.add_argument("--identity", default="browser-test")
    args = parser.parse_args()
    asyncio.run(main(args.room, args.identity))
