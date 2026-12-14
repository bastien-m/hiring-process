from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlmodel.ext.asyncio.session import AsyncSession


async def test_migrations_apply_from_an_empty_database(session: AsyncSession, alembic_config: Config) -> None:
    # The migrated_database fixture empties the database and runs the migrations
    current = await session.scalar(text("SELECT version_num FROM alembic_version"))

    assert current is not None
    assert current == ScriptDirectory.from_config(alembic_config).get_current_head()


def test_models_and_migrations_are_in_sync(migrated_database: None, alembic_config: Config) -> None:
    # Raises if a model change has no migration
    command.check(alembic_config)
