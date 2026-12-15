import pytest
from sqlmodel.ext.asyncio.session import AsyncSession

from src.users.models import User
from src.users.service import password_hasher

PASSWORD = "Secret123"


@pytest.fixture(scope="session")
def password_hash() -> str:
    """Computed once, because hashing is slow."""
    return password_hasher.hash(PASSWORD)


@pytest.fixture
async def user(session: AsyncSession, password_hash: str) -> User:
    """A user who signed up as jane@example.com, with the password Secret123."""
    user = User(email="jane@example.com", password_hash=password_hash)
    session.add(user)
    await session.commit()
    return user
