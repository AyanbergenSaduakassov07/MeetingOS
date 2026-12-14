"""Installs from before the MeetingOS → Saidkeep rename keep working."""

import os
import subprocess
import sys
from pathlib import Path

from backend import auth, config


def test_legacy_env_var_is_mirrored_to_new_name():
    env = {**os.environ, "MEETINGOS_TEAMS": "1"}
    env.pop("SAIDKEEP_TEAMS", None)
    out = subprocess.run(
        [sys.executable, "-c", "import backend, os; print(os.environ['SAIDKEEP_TEAMS'])"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
        cwd=Path(__file__).parents[2],
    )
    assert out.stdout.strip() == "1"


def test_new_env_var_wins_over_legacy():
    env = {**os.environ, "MEETINGOS_TEAMS": "1", "SAIDKEEP_TEAMS": "0"}
    out = subprocess.run(
        [sys.executable, "-c", "import backend, os; print(os.environ['SAIDKEEP_TEAMS'])"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
        cwd=Path(__file__).parents[2],
    )
    assert out.stdout.strip() == "0"


def test_existing_meetingos_db_is_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "_data_dir", tmp_path)
    assert config.get_db_path().name == "saidkeep.db"
    (tmp_path / "meetingos.db").touch()
    assert config.get_db_path().name == "meetingos.db"
    (tmp_path / "saidkeep.db").touch()
    assert config.get_db_path().name == "saidkeep.db"


def test_legacy_session_cookie_still_authenticates():
    key = "k" * 32
    token = auth._session_token(key)
    for name in (auth.SESSION_COOKIE, auth.LEGACY_SESSION_COOKIE):
        assert auth.is_authenticated({b"cookie": f"{name}={token}".encode()}, key)


def test_legacy_var_loaded_from_dotenv_is_mirrored(monkeypatch):
    monkeypatch.setenv("SAIDKEEP_TEAMS", "")  # records the original so undo restores it
    monkeypatch.delenv("SAIDKEEP_TEAMS")
    monkeypatch.setenv("MEETINGOS_TEAMS", "1")  # as if load_dotenv ran after import
    import backend

    backend.mirror_legacy_env()
    assert os.environ["SAIDKEEP_TEAMS"] == "1"
