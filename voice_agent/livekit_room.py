"""Local LiveKit development room and participant token helpers."""

import os

from dotenv import load_dotenv
from livekit import api


def local_settings() -> tuple[str, str, str]:
    load_dotenv()
    return (
        os.getenv("LIVEKIT_URL", "http://127.0.0.1:7880"),
        os.getenv("LIVEKIT_API_KEY", "devkey"),
        os.getenv("LIVEKIT_API_SECRET", "secret"),
    )


def participant_token(room: str, identity: str) -> str:
    _, key, secret = local_settings()
    return (
        api.AccessToken(key, secret)
        .with_identity(identity)
        .with_grants(api.VideoGrants(room_join=True, room=room))
        .to_jwt()
    )


async def create_room(room: str) -> None:
    url, key, secret = local_settings()
    async with api.LiveKitAPI(url=url, api_key=key, api_secret=secret) as client:
        await client.room.create_room(api.CreateRoomRequest(name=room))
