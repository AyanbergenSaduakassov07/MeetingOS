"""Saidkeep runtime configuration: data directory, storage paths, egress allowlist, tenant pinning."""

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

DIARIZATION_PROVIDER_ENV = "DIARIZATION_PROVIDER"


def diarization_provider() -> str:
    """Use local diarization by default when transcription has no speaker labels."""
    return os.environ.get(DIARIZATION_PROVIDER_ENV, "pyannote_local").strip().lower()


# Default data directory (used in development)
_data_dir = Path("data").resolve()


def _path_relative_to_any_data_dir(path: Path) -> Path | None:
    """Extract the path within a data dir from an absolute or relative path."""
    parts = path.parts
    for idx, part in enumerate(parts):
        if part != "data":
            continue

        tail = parts[idx + 1 :]
        if tail:
            return Path(*tail)
        return Path()

    return None


def set_data_dir(path: str | Path):
    """
    Set the data directory path.

    Args:
        path: Path to the data directory
    """
    global _data_dir
    _data_dir = Path(path).resolve()
    _data_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Data directory set to: %s", _data_dir)


def get_data_dir() -> Path:
    """
    Get the data directory path.

    Returns:
        Path to the data directory
    """
    return _data_dir


def to_storage_path(path: str | Path) -> str:
    """Convert a filesystem path to a DB-safe path relative to the data dir."""
    resolved_path = Path(path).resolve()

    # The real data dir wins; the "after data/" guess would turn
    # data/demo/recordings/x into demo/recordings/x.
    if resolved_path.is_relative_to(_data_dir):
        return str(resolved_path.relative_to(_data_dir))

    relative_to_any_data_dir = _path_relative_to_any_data_dir(resolved_path)
    if relative_to_any_data_dir is not None:
        return str(relative_to_any_data_dir)
    return str(resolved_path)


def resolve_storage_path(path: str | Path | None) -> Path | None:
    """Resolve a DB-stored path against the configured data dir."""
    if path is None:
        return None

    stored_path = Path(path)
    # Empty paths (e.g. failed uploads) must not resolve to the data
    # dir itself, which exists and would defeat the callers' 404 guards.
    # Path("") is truthy, so check parts rather than the raw value.
    if not stored_path.parts:
        return None
    if stored_path.is_absolute():
        rebased_path = _path_relative_to_any_data_dir(stored_path)
        if rebased_path is not None:
            candidate = (_data_dir / rebased_path).resolve()
            if candidate.exists() or not stored_path.exists():
                return candidate

        return stored_path

    # Strip a leading "data/" so "data/recordings/x" does not nest as
    # "<data_dir>/data/recordings/x".
    if stored_path.parts and stored_path.parts[0] == "data":
        stored_path = Path(*stored_path.parts[1:]) if len(stored_path.parts) > 1 else Path()

    return (_data_dir / stored_path).resolve()


def get_db_path() -> Path:
    """Get database file path; an install from before the rename keeps its meetingos.db."""
    legacy = _data_dir / "meetingos.db"
    current = _data_dir / "saidkeep.db"
    return legacy if legacy.exists() and not current.exists() else current


def get_recordings_dir() -> Path:
    """Get meeting recordings directory path."""
    path = _data_dir / "recordings"
    path.mkdir(parents=True, exist_ok=True)
    return path


# -- outbound inference endpoints -----------------------------------------

# Every recording and every transcript this system processes is sent to
# whatever host ``OPENAI_BASE_URL`` names. Read unvalidated, that env var is a
# one-line data-exfiltration switch: point it anywhere and all meeting audio
# and text follows, with nothing in the logs saying the destination changed.
#
# The allowlist is not a strong control — anyone who can set OPENAI_BASE_URL
# can usually also set this — but it turns a silent redirect into a deliberate,
# logged act, which is the difference between a mistake and a decision.
DEFAULT_ALLOWED_INFERENCE_HOSTS = (
    "api.openai.com",
    "api.anthropic.com",
    "openrouter.ai",
)

INFERENCE_HOST_ALLOWLIST_ENV = "SAIDKEEP_ALLOWED_INFERENCE_HOSTS"


def allowed_inference_hosts() -> set[str]:
    """Hosts meeting audio and transcripts may be sent to."""
    extra = os.environ.get(INFERENCE_HOST_ALLOWLIST_ENV, "")
    return set(DEFAULT_ALLOWED_INFERENCE_HOSTS) | {host.strip().lower() for host in extra.split(",") if host.strip()}


def validate_inference_base_url(base_url: str | None, *, provider: str) -> str | None:
    """Refuse a base URL whose host is not allowlisted.

    Returns the URL unchanged when it is acceptable (including ``None``, which
    means the SDK default). Raises ``ValueError`` otherwise, at startup rather
    than mid-meeting.
    """
    if not base_url:
        return base_url

    from urllib.parse import urlparse

    parsed = urlparse(base_url)
    host = (parsed.hostname or "").lower()
    allowed = allowed_inference_hosts()

    if parsed.scheme not in ("https", "http"):
        raise ValueError(f"{provider}: base URL {base_url!r} is not http(s).")
    if parsed.scheme == "http" and host not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError(
            f"{provider}: refusing plaintext http to {host!r}. Meeting audio and "
            "transcripts must not cross the network unencrypted."
        )
    if host not in allowed and host not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError(
            f"{provider}: host {host!r} is not in the inference allowlist "
            f"({', '.join(sorted(allowed))}). Every recording and transcript is sent "
            f"to this host, so adding one is a data-residency decision: set "
            f"{INFERENCE_HOST_ALLOWLIST_ENV} explicitly to accept it."
        )

    logger.info("%s: outbound inference endpoint is %s", provider, host)
    return base_url


# Tenant pinning.
#
# There is no authentication in v0.1, and every route that takes an ``org_id``
# takes it from the request. For the org-wide copilot that is a whole-tenant
# read behind one parameter: pass another org's id and its entire corpus
# answers your question.
#
# Authentication plus a server-side binding is the real fix and is not built
# here. ``SAIDKEEP_ORG_ID`` is the control that can exist without it: set it,
# and the process serves exactly one organisation — a request naming any other
# is refused rather than answered. Unset, behaviour is unchanged, which keeps
# single-org development installs working as they do today.
#
# This bounds a misdirected or curious request. It does not stop anyone who can
# reach the port and set the variable, because nothing here can.
PINNED_ORG_ENV = "SAIDKEEP_ORG_ID"


def pinned_org_id() -> str | None:
    """The single organisation this process serves, if one was pinned."""
    return os.environ.get(PINNED_ORG_ENV, "").strip() or None
