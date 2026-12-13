from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings
from sqlalchemy import URL

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings. Each field can be overridden by the environment variable of the same name."""

    # Defaults match docker-compose.yml
    db_host: str = "127.0.0.1"
    db_port: int = 5632
    db_user: str = "hiring"
    db_name: str = "hiring"
    db_password_file: Path = PROJECT_ROOT / "secrets" / "pg_password.txt"

    @property
    def database_url(self) -> URL:
        try:
            password = self.db_password_file.read_text().strip()
        except FileNotFoundError as error:
            raise RuntimeError(
                f"Database password file not found: {self.db_password_file}. Create it, or set DB_PASSWORD_FILE."
            ) from error
        return URL.create(
            "postgresql+psycopg",
            username=self.db_user,
            password=password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
