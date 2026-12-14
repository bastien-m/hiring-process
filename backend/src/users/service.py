from asyncer import asyncify
from psycopg.errors import UniqueViolation
from pwdlib import PasswordHash
from pydantic import SecretStr
from sqlalchemy.exc import IntegrityError
from sqlmodel.ext.asyncio.session import AsyncSession

from src.users.exceptions import EmailAlreadyUsed
from src.users.models import User

EMAIL_CONSTRAINT = "user_account_email_key"

password_hasher = PasswordHash.recommended()


async def create_user(session: AsyncSession, email: str, password: SecretStr) -> User:
    # Hashing is slow by design: in a thread, it doesn't block the other requests
    password_hash = await asyncify(password_hasher.hash)(password.get_secret_value())
    user = User(email=email, password_hash=password_hash)
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as error:
        # Not checked beforehand with a query: two simultaneous requests could both pass
        if isinstance(error.orig, UniqueViolation) and error.orig.diag.constraint_name == EMAIL_CONSTRAINT:
            await session.rollback()
            raise EmailAlreadyUsed from None
        raise
    return user
