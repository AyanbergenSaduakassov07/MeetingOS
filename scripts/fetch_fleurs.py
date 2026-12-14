#!/usr/bin/env python3
"""Download FLEURS test utterances and record them in the ASR manifest.

    .venv/bin/python scripts/fetch_fleurs.py                 # 25 kk + 25 ru
    .venv/bin/python scripts/fetch_fleurs.py --limit 10      # smaller run

FLEURS (google/fleurs) is used because it is the only public Kazakh speech
corpus with a citable licence and language-matched Russian, and because the
rule for this repo is: only public corpora for audio that ends up in a report.

Audio lands in ``~/saidkeep-asr-data/fleurs/<lang>/`` and never in the repo;
the manifest keeps the hashes, so an eval run can prove it scored the audio it
was measured against.

FLEURS ships the whole test split as one ~600 MB tar.gz per language and this
script streams it, writing out only the requested utterances. The archive is
not kept.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import tarfile
import urllib.request
from pathlib import Path

logger = logging.getLogger("fetch_fleurs")

REPO = "google/fleurs"
MANIFEST_PATH = (
    Path(__file__).resolve().parent.parent / "backend" / "eval" / "asr_manifest.json"
)
_LEGACY_DATA_DIR = Path.home() / "meetingos-asr-data"  # downloaded before the rename
DEFAULT_DATA_DIR = _LEGACY_DATA_DIR if _LEGACY_DATA_DIR.exists() else Path.home() / "saidkeep-asr-data"

# manifest language -> FLEURS config directory
FLEURS_CONFIGS = {"kk": "kk_kz", "ru": "ru_ru"}


def resolve_url(path: str) -> str:
    return f"https://huggingface.co/datasets/{REPO}/resolve/main/{path}"


def download_to(url: str, target: Path) -> None:
    """Stream a URL to a file, so a 600 MB archive never sits in memory."""
    with urllib.request.urlopen(url) as response, target.open("wb") as handle:
        while chunk := response.read(1024 * 1024):
            handle.write(chunk)


def read_references(config: str, limit: int, cache_dir: Path) -> list[dict]:
    """Read the first ``limit`` rows of FLEURS test.tsv for one language.

    Column layout: id, filename, raw transcription, normalised transcription,
    characters, samples, gender. The raw column is used as the reference:
    normalisation strips its punctuation and case at scoring time anyway.
    """
    tsv_path = cache_dir / f"{config}.test.tsv"
    if not tsv_path.exists():
        cache_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Downloading %s", tsv_path.name)
        download_to(resolve_url(f"data/{config}/test.tsv"), tsv_path)

    rows: list[dict] = []
    for line in tsv_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        columns = line.split("\t")
        if len(columns) < 4:
            continue
        rows.append({"filename": columns[1], "reference": columns[2]})
        if len(rows) >= limit:
            break
    return rows


def extract_utterances(config: str, wanted: set[str], target_dir: Path) -> None:
    """Stream the audio tar.gz and write only the wanted ``<id>.wav`` files."""
    target_dir.mkdir(parents=True, exist_ok=True)
    url = resolve_url(f"data/{config}/audio/test.tar.gz")
    logger.info("Streaming %s", url)

    with (
        urllib.request.urlopen(url) as response,
        tarfile.open(fileobj=response, mode="r|gz") as archive,
    ):
        for member in archive:
            if not member.isfile():
                continue
            if Path(member.name).name not in wanted:
                continue
            source = archive.extractfile(member)
            if source is None:
                continue
            (target_dir / Path(member.name).name).write_bytes(source.read())
            wanted.discard(Path(member.name).name)
            if not wanted:
                # Nothing left to find: stop reading rather than download the rest.
                logger.info("All requested utterances extracted")
                return
    if wanted:
        logger.warning("Archive ended with %d requested file(s) missing", len(wanted))


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch_language(lang: str, limit: int, data_dir: Path) -> list[dict]:
    """Download one language's utterances and return its manifest entries."""
    config = FLEURS_CONFIGS[lang]
    cache_dir = data_dir / "fleurs" / "_meta"
    target_dir = data_dir / "fleurs" / lang

    rows = read_references(config, limit, cache_dir)
    extract_utterances(config, {row["filename"] for row in rows}, target_dir)

    entries: list[dict] = []
    for index, row in enumerate(rows, start=1):
        audio = target_dir / row["filename"]
        if not audio.exists():
            logger.warning("Missing audio for %s, skipping", row["filename"])
            continue
        entries.append(
            {
                "id": f"fleurs-{lang}-{index:03d}",
                "lang": lang,
                "audio": str(audio.relative_to(data_dir)),
                "sha256": sha256_of(audio),
                "reference": row["reference"],
            }
        )
    logger.info("%s: %d utterance(s) ready", lang, len(entries))
    return entries


def load_manifest() -> list[dict]:
    if not MANIFEST_PATH.exists():
        return []
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def write_manifest(entries: list[dict]) -> None:
    entries = sorted(entries, key=lambda entry: (entry["lang"], entry["id"]))
    MANIFEST_PATH.write_text(
        json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    logger.info("Wrote %s (%d entries)", MANIFEST_PATH, len(entries))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limit", type=int, default=25, help="utterances per language (default: 25)"
    )
    parser.add_argument(
        "--langs",
        nargs="+",
        default=sorted(FLEURS_CONFIGS),
        choices=sorted(FLEURS_CONFIGS),
    )
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )

    fetched: dict[str, list[dict]] = {}
    for lang in args.langs:
        fetched[lang] = fetch_language(lang, args.limit, args.data_dir)

    # Replace the fetched languages wholesale and keep the rest: re-running for
    # `kk` must not drop a `ru` block that was fetched in an earlier run.
    kept = [entry for entry in load_manifest() if entry["lang"] not in fetched]
    write_manifest(kept + [entry for entries in fetched.values() for entry in entries])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
