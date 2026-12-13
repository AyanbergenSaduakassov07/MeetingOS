"""Resolve the optional diarization backend separately from transcription."""

import logging
from pathlib import Path

from .. import config
from . import get_transcription_provider
from .base import DiarizationResult, Diarizer

logger = logging.getLogger(__name__)


class NoOpDiarizer:
    async def diarize(self, audio_path: Path) -> DiarizationResult:
        return DiarizationResult(turns=[])


def get_diarizer() -> Diarizer:
    name = config.diarization_provider()
    if name == "pyannote_local":
        return get_transcription_provider(name)
    if name != "off":
        logger.warning("Unknown DIARIZATION_PROVIDER, skipping local diarization")
    return NoOpDiarizer()
