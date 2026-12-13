from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine


def test_migrations_apply_from_an_empty_database(engine: Engine, alembic_config: Config) -> None:
    # The engine fixture empties the database and runs the migrations
    with engine.connect() as connection:
        current = MigrationContext.configure(connection).get_current_revision()

    assert current is not None
    assert current == ScriptDirectory.from_config(alembic_config).get_current_head()


def test_models_and_migrations_are_in_sync(engine: Engine, alembic_config: Config) -> None:
    # Raises if a model change has no migration
    command.check(alembic_config)
