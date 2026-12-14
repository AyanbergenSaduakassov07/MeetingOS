#!/usr/bin/env python3
"""Score Kazakh and Russian ASR with faster-whisper against FLEURS.

    python -m backend.eval.run_asr_eval --models large-v3-turbo --langs kk ru --limit 5
    python -m backend.eval.run_asr_eval --models large-v3-turbo large-v3 \\
        --langs kk ru --limit 25 --out docs/research/asr-eval-2026-12-13.md

What it measures
----------------
For every model and utterance it transcribes the FLEURS audio locally and
compares the hypothesis to the published reference with WER and CER
(``backend.eval.asr_metrics``). The table reports the mean per-utterance rate,
not a pooled one, so a single long utterance cannot dominate the headline.

Every file is hashed before it is scored. A manifest entry whose sha256 does not
match the file on disk is skipped with a warning: a score computed on the wrong
audio is worse than no score.

Runs on CPU with ``int8`` weights. That is the honest default for a laptop and
it is stated in the output, because WER does not change with quantisation but
seconds per utterance very much does.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from backend.eval.asr_metrics import cer, wer

logger = logging.getLogger("asr_eval")

EVAL_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = EVAL_DIR / "asr_manifest.json"
_LEGACY_DATA_DIR = Path.home() / "meetingos-asr-data"  # downloaded before the rename
DEFAULT_DATA_DIR = _LEGACY_DATA_DIR if _LEGACY_DATA_DIR.exists() else Path.home() / "saidkeep-asr-data"
DEVICE = "cpu"
COMPUTE_TYPE = "int8"

# Whisper has no dedicated Kazakh token; faster-whisper still accepts "kk".
# shortcut: fixed language per utterance from the manifest, revisit if
# code-switched (kk-ru) recordings enter the corpus.
WHISPER_LANGUAGE = {"kk": "kk", "ru": "ru", "kk-ru": None}


@dataclass
class Rate:
    """One model and language cell of the results table."""

    model: str
    lang: str
    wers: list[float] = field(default_factory=list)
    cers: list[float] = field(default_factory=list)
    seconds: list[float] = field(default_factory=list)

    def add(self, reference: str, hypothesis: str, elapsed: float, lang: str = "kk") -> None:
        self.wers.append(wer(reference, hypothesis, lang))
        self.cers.append(cer(reference, hypothesis, lang))
        self.seconds.append(elapsed)

    @property
    def count(self) -> int:
        return len(self.wers)

    @staticmethod
    def _mean(values: list[float]) -> float:
        return sum(values) / len(values) if values else 0.0

    @property
    def wer(self) -> float:
        return self._mean(self.wers)

    @property
    def cer(self) -> float:
        return self._mean(self.cers)

    @property
    def seconds_per_utterance(self) -> float:
        return self._mean(self.seconds)


def load_manifest(path: Path, langs: list[str], limit: int) -> list[dict]:
    entries = json.loads(path.read_text(encoding="utf-8"))
    selected = [entry for entry in entries if entry["lang"] in langs]
    # Keep the first `limit` per language rather than globally, so --limit 25
    # with two languages means 25 of each.
    per_lang: dict[str, int] = {}
    result: list[dict] = []
    for entry in selected:
        seen = per_lang.get(entry["lang"], 0)
        if seen >= limit:
            continue
        per_lang[entry["lang"]] = seen + 1
        result.append(entry)
    return result


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verified_audio(entry: dict, data_dir: Path) -> Path | None:
    """Return the audio path if it exists and matches the manifest hash."""
    path = data_dir / entry["audio"]
    if not path.exists():
        logger.warning("%s: audio missing at %s, skipping", entry["id"], path)
        return None
    actual = sha256_of(path)
    if actual != entry["sha256"]:
        logger.warning("%s: sha256 mismatch (%s != %s), skipping", entry["id"], actual, entry["sha256"])
        return None
    return path


def transcribe(model, path: Path, entry: dict) -> tuple[str, float]:
    """Transcribe one file and return the joined text plus elapsed seconds."""
    started = time.perf_counter()
    segments, _info = model.transcribe(str(path), language=WHISPER_LANGUAGE[entry["lang"]], beam_size=5)
    text = " ".join(segment.text.strip() for segment in segments).strip()
    return text, time.perf_counter() - started


def score_model(model_name: str, entries: list[dict], data_dir: Path) -> list[Rate]:
    from faster_whisper import WhisperModel

    logger.info("Loading %s (device=%s, compute_type=%s)", model_name, DEVICE, COMPUTE_TYPE)
    started = time.perf_counter()
    model = WhisperModel(
        model_name,
        device=DEVICE,
        compute_type=COMPUTE_TYPE,
        download_root=str(data_dir / "models"),
    )
    logger.info("%s ready in %.1fs", model_name, time.perf_counter() - started)

    rates: dict[str, Rate] = {}
    for entry in entries:
        rate = rates.setdefault(entry["lang"], Rate(model=model_name, lang=entry["lang"]))
        path = verified_audio(entry, data_dir)
        if path is None:
            continue
        try:
            hypothesis, elapsed = transcribe(model, path, entry)
        except (OSError, RuntimeError) as exc:
            logger.warning("%s: transcription failed (%s), skipping", entry["id"], exc)
            continue
        rate.add(entry["reference"], hypothesis, elapsed, entry["lang"])
        logger.info("%s %s: %.2fs | %s", model_name, entry["id"], elapsed, hypothesis[:70])
    return [rates[lang] for lang in sorted(rates)]


def markdown_table(rates: list[Rate]) -> str:
    lines = ["| model | lang | n | WER | CER | sec/utt |", "|---|---|---|---|---|---|"]
    for rate in rates:
        lines.append(
            f"| {rate.model} | {rate.lang} | {rate.count} | "
            f"{rate.wer:.3f} | {rate.cer:.3f} | {rate.seconds_per_utterance:.2f} |"
        )
    return "\n".join(lines)


def settings_block(args: argparse.Namespace, entries: list[dict], manifest: Path) -> str:
    per_lang: dict[str, int] = {}
    for entry in entries:
        per_lang[entry["lang"]] = per_lang.get(entry["lang"], 0) + 1
    counted = ", ".join(f"{lang} {count}" for lang, count in sorted(per_lang.items()))
    return "\n".join(
        [
            f"- date: {datetime.now(UTC).isoformat(timespec='seconds')}",
            f"- models: {', '.join(args.models)}",
            f"- utterances selected (scored count per row in n): {counted}",
            f"- device: {DEVICE}, compute_type: {COMPUTE_TYPE}, beam_size: 5",
            f"- manifest: `{manifest.name}`",
            "- corpus: FLEURS test split (google/fleurs, CC BY 4.0), references are the published transcripts",
            "- WER/CER: mean of per-utterance rates after normalisation (lowercase, punctuation stripped)",
        ]
    )


def write_report(path: Path, table: str, settings: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "# ASR eval: Whisper on FLEURS kk/ru",
                "",
                "Local faster-whisper, CPU int8. WER and CER are means of per-utterance rates.",
                "",
                "## Settings",
                "",
                settings,
                "",
                "## Results",
                "",
                table,
                "",
            ]
        ),
        encoding="utf-8",
    )
    logger.info("Wrote %s", path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", default=["large-v3-turbo", "large-v3"])
    parser.add_argument("--langs", nargs="+", default=["kk", "ru"], choices=sorted(WHISPER_LANGUAGE))
    parser.add_argument("--limit", type=int, default=25, help="utterances per language")
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--out", type=Path, help="write the markdown report here")
    args = parser.parse_args()

    # Root stays quiet so the HTTP and decoder libraries' per-request INFO
    # lines do not bury the run log; this module logs its own progress.
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    logger.setLevel(logging.INFO)

    entries = load_manifest(args.manifest, args.langs, args.limit)
    if not entries:
        logger.error("No manifest entries for %s. Run scripts/fetch_fleurs.py first.", args.langs)
        return 2

    rates: list[Rate] = []
    for model_name in args.models:
        rates.extend(score_model(model_name, entries, args.data_dir))

    table = markdown_table(rates)
    if args.out:
        write_report(args.out, table, settings_block(args, entries, args.manifest))
    print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
