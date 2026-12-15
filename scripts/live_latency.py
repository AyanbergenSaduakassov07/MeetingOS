"""Measure live-caption delay: replay a WAV in real time through the recognizer.

    python scripts/live_latency.py path/to.wav [--asr local|stub|google] [--seconds 60] [--lang en]

Prints P50/P95 seconds from end of speech to final caption. Any format PyAV can read.
"""

from __future__ import annotations

import argparse
import asyncio
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.live.asr import get_asr

CHUNK_MS = 100  # the browser worklet sends similar-sized frames


def _pcm16_16k(path: str, seconds: float) -> bytes:
    import av  # already a backend dependency; avoids needing ffmpeg on PATH

    out = bytearray()
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16_000)
    with av.open(path) as container:
        for frame in container.decode(audio=0):
            for piece in resampler.resample(frame):
                out.extend(bytes(piece.planes[0])[: piece.samples * 2])
            if len(out) >= int(seconds * 32_000):
                break
    return bytes(out[: int(seconds * 32_000)])


async def run(path: str, asr_name: str, seconds: float, lang: str | None) -> None:
    pcm = _pcm16_16k(path, seconds)
    asr = get_asr(asr_name)
    await asr.start(language=lang)
    first = time.monotonic()
    lags: list[float] = []

    async def collect() -> None:
        async for event in asr.events():
            if event.kind == "final":
                lag = time.monotonic() - first - event.t_audio_end_ms / 1000
                lags.append(max(0.0, lag))
                print(
                    f"{event.t_audio_end_ms / 1000:7.1f}s  +{lags[-1]:4.1f}s  {event.text[:70]}"
                )

    task = asyncio.create_task(collect())
    step = CHUNK_MS * 32
    for i in range(0, len(pcm), step):
        await asr.send(pcm[i : i + step])
        await asyncio.sleep(CHUNK_MS / 1000)
    await asr.close()
    await asyncio.wait_for(task, 120)
    if lags:
        lags.sort()
        p95 = lags[min(len(lags) - 1, int(len(lags) * 0.95))]
        print(
            f"\n{len(lags)} finals  P50 {statistics.median(lags):.1f}s  P95 {p95:.1f}s  max {lags[-1]:.1f}s"
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("wav")
    ap.add_argument("--asr", default="local")
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--lang", default=None)
    a = ap.parse_args()
    asyncio.run(run(a.wav, a.asr, a.seconds, a.lang))
