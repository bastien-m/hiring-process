import json
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.users.models import User
from src.users.service import password_hasher

EMAIL = "jane@example.com"
PASSWORD = "Secret123"


async def test_signup_creates_a_user(client: AsyncClient, session: AsyncSession) -> None:
    response = await client.post("/signup", json={"email": EMAIL, "password": PASSWORD})

    assert response.status_code == 201
    user = (await session.exec(select(User))).one()
    # The exact body: neither the password nor its hash
    assert response.json() == {
        "id": str(user.id),
        "email": EMAIL,
        "created_at": user.created_at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    assert user.email == EMAIL
    assert datetime.now(UTC) - user.created_at < timedelta(minutes=1)
    assert PASSWORD not in user.password_hash
    assert password_hasher.verify(PASSWORD, user.password_hash)


@pytest.mark.parametrize("second_email", [EMAIL, "Jane@Example.com"])
async def test_signup_refuses_an_email_already_used(
    client: AsyncClient, session: AsyncSession, second_email: str
) -> None:
    await client.post("/signup", json={"email": EMAIL, "password": PASSWORD})
    response = await client.post("/signup", json={"email": second_email, "password": "Another123"})

    assert response.status_code == 409
    assert response.json() == {"detail": "An account already exists with this email"}
    user = (await session.exec(select(User))).one()
    assert password_hasher.verify(PASSWORD, user.password_hash)


async def test_signup_saves_the_email_in_lowercase(client: AsyncClient) -> None:
    response = await client.post("/signup", json={"email": "Jane@Example.com", "password": PASSWORD})

    assert response.json()["email"] == EMAIL


@pytest.mark.parametrize("password", ["Secret12", "S1" + "a" * 126, " Secret 123 "])
async def test_signup_accepts_passwords_within_the_rules(
    client: AsyncClient, session: AsyncSession, password: str
) -> None:
    response = await client.post("/signup", json={"email": EMAIL, "password": password})

    assert response.status_code == 201
    user = (await session.exec(select(User))).one()
    assert password_hasher.verify(password, user.password_hash)


@pytest.mark.parametrize(
    ("password", "broken_rules"),
    [
        ("Secret1", "at least 8 characters"),
        ("S1" + "a" * 127, "at most 128 characters"),
        ("secret123", "at least 1 uppercase letter"),
        ("SecretSecret", "at least 1 digit"),
        ("secret", "at least 8 characters, at least 1 uppercase letter, at least 1 digit"),
    ],
)
async def test_signup_reports_every_broken_password_rule(
    client: AsyncClient, session: AsyncSession, password: str, broken_rules: str
) -> None:
    response = await client.post("/signup", json={"email": EMAIL, "password": password})

    assert response.status_code == 422
    # The exact body: no submitted value
    assert response.json() == {
        "detail": [
            {
                "type": "password_rules",
                "loc": ["body", "password"],
                "msg": f"The password must have {broken_rules}",
            }
        ]
    }
    assert (await session.exec(select(User))).all() == []


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"email": "not-an-email", "password": PASSWORD}, "email"),
        ({"password": PASSWORD}, "email"),
        ({"email": EMAIL}, "password"),
        ({"email": EMAIL, "password": [PASSWORD]}, "password"),
        # Valid JSON, but not valid text: it can't be hashed
        ({"email": EMAIL, "password": PASSWORD + "\ud800"}, "password"),
    ],
)
async def test_signup_refuses_an_invalid_body_without_repeating_it(
    client: AsyncClient, body: dict[str, object], field: str
) -> None:
    # Encoded here because HTTPX can't encode the last case
    response = await client.post("/signup", content=json.dumps(body), headers={"Content-Type": "application/json"})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert PASSWORD not in response.text


async def test_signup_does_not_repeat_malformed_json(client: AsyncClient) -> None:
    response = await client.post(
        "/signup", content=f'{{"password": "{PASSWORD}",,}}', headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422
    assert PASSWORD not in response.text
