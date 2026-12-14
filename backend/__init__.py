"""Saidkeep backend (formerly MeetingOS)."""

import os

__version__ = "0.2.0"


def mirror_legacy_env() -> None:
    """Copy each MEETINGOS_* var into SAIDKEEP_* unless the new name is already set.

    Runs on import and again after every .env load, since .env is read later.
    """
    for key, value in list(os.environ.items()):
        if key.startswith("MEETINGOS_"):
            os.environ.setdefault("SAIDKEEP_" + key.removeprefix("MEETINGOS_"), value)


mirror_legacy_env()
