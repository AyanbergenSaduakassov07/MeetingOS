"""Meeting audio connectors for live captioning."""

from .base import MeetingConnector
from .recall import AUDIO_PATH, RecallConnector, decode_audio

__all__ = ["AUDIO_PATH", "create_connector", "decode_audio"]


def create_connector(*, route_prefix: str, token: str, org_id: str, meeting_id: str) -> MeetingConnector:
    return RecallConnector(route_prefix=route_prefix, token=token, org_id=org_id, meeting_id=meeting_id)
