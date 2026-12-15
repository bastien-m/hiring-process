from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from src.config import PROJECT_ROOT

JWT_SECRET_MIN_BYTES = 32


class AuthSettings(BaseSettings):
    """Each field can be overridden by an environment variable, e.g. AUTH_SECURE_COOKIE."""

    model_config = SettingsConfigDict(env_prefix="AUTH_")

    jwt_secret_file: Path = PROJECT_ROOT / "secrets" / "jwt_secret.txt"
    access_token_lifetime: timedelta = timedelta(minutes=15)
    refresh_token_lifetime: timedelta = timedelta(days=7)
    # Only turned off by `just dev`, because some browsers refuse secure cookies on http://localhost
    secure_cookie: bool = True

    @property
    def jwt_secret(self) -> str:
        how_to_create = f"Create it with: openssl rand -hex 32 > {self.jwt_secret_file}"
        try:
            secret = self.jwt_secret_file.read_text().strip()
        except FileNotFoundError as error:
            raise RuntimeError(f"JWT secret file not found: {self.jwt_secret_file}. {how_to_create}") from error
        if len(secret.encode()) < JWT_SECRET_MIN_BYTES:
            raise RuntimeError(
                f"JWT secret shorter than {JWT_SECRET_MIN_BYTES} bytes: {self.jwt_secret_file}. {how_to_create}"
            )
        return secret


@lru_cache
def get_auth_settings() -> AuthSettings:
    return AuthSettings()
