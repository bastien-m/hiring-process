from sqlmodel import SQLModel

# Constraint names in the style of Postgres, predictable so that migrations can refer to them later.
# This is here because it only applies to tables defined afterwards, and this file runs before any other src module.
SQLModel.metadata.naming_convention = {
    "ix": "%(column_0_N_label)s_idx",
    "uq": "%(table_name)s_%(column_0_N_name)s_key",
    "ck": "%(table_name)s_%(constraint_name)s_check",
    "fk": "%(table_name)s_%(column_0_N_name)s_fkey",
    "pk": "%(table_name)s_pkey",
}
