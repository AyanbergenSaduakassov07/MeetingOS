"""Optional local speaker diarization using pyannote.audio 3.x."""

from __future__ import annotations

import asyncio
import logging
import os
from functools import cached_property
from pathlib import Path
from threading import Lock

from ..base import (
    DiarizationResult,
    SpeakerTurn,
    TranscriptionConfig,
    TranscriptionError,
    TranscriptionProvider,
    TranscriptionResult,
)

logger = logging.getLogger(__name__)


def default_config() -> TranscriptionConfig:
    return TranscriptionConfig(
        name="pyannote_local",
        model=os.environ.get("PYANNOTE_MODEL", "pyannote/speaker-diarization-3.1"),
        api_key_env="HUGGINGFACE_TOKEN",
        supports_diarization=True,
    )


class PyannoteLocalProvider(TranscriptionProvider):
    """Load the gated weights on first use and run inference off the event loop."""

    def __init__(self, config: TranscriptionConfig | None = None) -> None:
        super().__init__(config or default_config())
        self._lock = Lock()

    def is_configured(self) -> bool:
        return bool(os.environ.get(self.config.api_key_env or "", "").strip())

    async def transcribe(
        self,
        audio_path: Path,
        *,
        language: str | None = None,
        prompt: str | None = None,
    ) -> TranscriptionResult:
        raise TranscriptionError("pyannote_local diarizes only — use a transcription provider for text.")

    @cached_property
    def _pipeline(self):
        try:
            from pyannote.audio import Pipeline
        except ImportError:
            logger.info("pyannote.audio is unavailable; install backend/requirements-local.txt to enable diarization")
            return None

        token = os.environ.get(self.config.api_key_env or "", "").strip()
        pipeline = Pipeline.from_pretrained(self.config.model, use_auth_token=token)
        if pipeline is None:
            raise TranscriptionError("Could not load pyannote diarization weights")
        return pipeline

    def _diarize_sync(self, audio_path: Path) -> DiarizationResult:
        with self._lock:
            pipeline = self._pipeline
            if pipeline is None:
                return DiarizationResult(turns=[])
            annotation = pipeline(str(audio_path))

        turns = [
            SpeakerTurn(round(span.start * 1000), round(span.end * 1000), label)
            for span, _, label in annotation.itertracks(yield_label=True)
        ]
        return DiarizationResult(
            turns=turns, speaker_count=len({turn.speaker_label for turn in turns}), provider=self.config.name
        )

    async def diarize(self, audio_path: Path) -> DiarizationResult:
        if not self.is_configured():
            return DiarizationResult(turns=[])
        return await asyncio.to_thread(self._diarize_sync, audio_path)
