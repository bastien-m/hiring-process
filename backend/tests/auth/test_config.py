from pathlib import Path

import pytest
from asgi_lifespan import LifespanManager

from src.auth.config import AuthSettings, get_auth_settings
from src.main import app


@pytest.mark.parametrize(
    ("content", "problem"), [(None, "not found"), ("a" * 31, "shorter than 32 bytes"), ("", "shorter than 32 bytes")]
)
async def test_api_does_not_start_without_a_valid_secret(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str | None, problem: str
) -> None:
    secret_file = tmp_path / "jwt_secret.txt"
    if content is not None:
        secret_file.write_text(content)
    monkeypatch.setenv("AUTH_JWT_SECRET_FILE", str(secret_file))
    get_auth_settings.cache_clear()

    try:
        with pytest.raises(RuntimeError, match=problem) as error:
            async with LifespanManager(app):
                pass
    finally:
        get_auth_settings.cache_clear()

    assert f"openssl rand -hex 32 > {secret_file}" in str(error.value)


def test_secret_is_read_without_trailing_newline(tmp_path: Path) -> None:
    secret_file = tmp_path / "jwt_secret.txt"
    secret_file.write_text("a" * 32 + "\n")

    assert AuthSettings(jwt_secret_file=secret_file).jwt_secret == "a" * 32
