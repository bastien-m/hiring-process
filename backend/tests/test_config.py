from pathlib import Path

import pytest

from src.config import Settings


def test_password_is_read_from_file_without_trailing_newline(tmp_path: Path) -> None:
    password_file = tmp_path / "password.txt"
    password_file.write_text("p@ss/word:1\n")

    url = Settings(db_password_file=password_file).database_url

    assert url.password == "p@ss/word:1"
    assert "p%40ss%2Fword%3A1@" in url.render_as_string(hide_password=False)


def test_missing_password_file_names_the_expected_path(tmp_path: Path) -> None:
    missing_file = tmp_path / "missing.txt"

    with pytest.raises(RuntimeError, match="password file not found") as error:
        _ = Settings(db_password_file=missing_file).database_url

    assert str(missing_file) in str(error.value)


def test_environment_overrides_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_HOST", "db.example.com")
    monkeypatch.setenv("DB_PORT", "6000")

    settings = Settings()

    assert (settings.db_host, settings.db_port) == ("db.example.com", 6000)
