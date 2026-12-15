import json
import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from httpx import AsyncClient, Response
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.auth.models import RefreshToken
from src.auth.service import create_access_token, hash_refresh_token
from src.users.models import User

EMAIL = "jane@example.com"
PASSWORD = "Secret123"
MINUTE = timedelta(minutes=1)


async def sign_in(client: AsyncClient, email: str = EMAIL, password: str = PASSWORD) -> Response:
    return await client.post("/signin", json={"email": email, "password": password})


async def get_me(client: AsyncClient, access_token: str) -> Response:
    return await client.get("/me", headers={"Authorization": f"Bearer {access_token}"})


def assert_not_authenticated(response: Response) -> None:
    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}
    assert response.headers["WWW-Authenticate"] == "Bearer"


# Signin


@pytest.mark.parametrize("email", [EMAIL, "Jane@Example.com"])
async def test_signin_returns_a_working_access_token(client: AsyncClient, user: User, email: str) -> None:
    response = await sign_in(client, email=email)

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    body = response.json()
    # The exact fields: the refresh token is only in the cookie
    assert body == {"access_token": body["access_token"], "token_type": "bearer", "expires_in": 900}
    assert (await get_me(client, body["access_token"])).json()["id"] == str(user.id)


async def test_signin_sets_the_refresh_token_in_a_protected_cookie(
    client: AsyncClient, session: AsyncSession, user: User
) -> None:
    response = await sign_in(client)

    token = response.cookies["refresh_token"]
    attributes = set(response.headers["Set-Cookie"].split("; ")[1:])
    assert attributes == {"HttpOnly", "Secure", "SameSite=strict", "Path=/", "Max-Age=604800"}
    saved = (await session.exec(select(RefreshToken))).one()
    assert saved.user_id == user.id
    assert saved.token_hash == hash_refresh_token(token) != token
    assert timedelta(days=7) - MINUTE < saved.expires_at - datetime.now(UTC) <= timedelta(days=7)


async def test_signin_does_not_say_which_of_email_or_password_is_wrong(client: AsyncClient, user: User) -> None:
    wrong_password = await sign_in(client, password="Wrong1234")
    unknown_email = await sign_in(client, email="unknown@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json() == {"detail": "Incorrect email or password"}
    assert wrong_password.headers == unknown_email.headers
    assert "Set-Cookie" not in wrong_password.headers


async def test_signin_does_not_apply_the_signup_password_rules(client: AsyncClient, user: User) -> None:
    assert (await sign_in(client, password="short")).status_code == 401


# The second one is valid JSON, but not valid text: it can't be hashed
@pytest.mark.parametrize("password", ["S1" + "a" * 127, PASSWORD + "\ud800"])
async def test_signin_refuses_passwords_that_cannot_be_checked(client: AsyncClient, password: str) -> None:
    response = await client.post(
        "/signin",
        content=json.dumps({"email": EMAIL, "password": password}),
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "password"]]
    assert PASSWORD not in response.text


async def test_signin_deletes_only_the_expired_sessions_of_the_user(
    client: AsyncClient, session: AsyncSession, user: User
) -> None:
    other_user = User(email="john@example.com", password_hash="unused")
    session.add(other_user)
    await session.flush()
    now = datetime.now(UTC)
    session.add(RefreshToken(user_id=user.id, token_hash="expired", expires_at=now - MINUTE))
    session.add(RefreshToken(user_id=user.id, token_hash="active", expires_at=now + MINUTE))
    session.add(RefreshToken(user_id=other_user.id, token_hash="other-user", expires_at=now - MINUTE))
    await session.commit()

    response = await sign_in(client)

    remaining = set((await session.exec(select(RefreshToken.token_hash))).all())
    assert remaining == {"active", "other-user", hash_refresh_token(response.cookies["refresh_token"])}


# Current user


async def test_me_returns_the_signed_in_user(client: AsyncClient, user: User, jwt_secret: str) -> None:
    response = await get_me(client, create_access_token(user.id, jwt_secret, MINUTE))

    assert response.status_code == 200
    # The exact fields: no password hash
    assert response.json() == {
        "id": str(user.id),
        "email": EMAIL,
        "created_at": user.created_at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


async def test_me_refuses_a_request_without_token(client: AsyncClient) -> None:
    assert_not_authenticated(await client.get("/me"))


async def test_me_refuses_invalid_tokens(client: AsyncClient, user: User, jwt_secret: str) -> None:
    claims = {"sub": str(user.id), "exp": datetime.now(UTC) + MINUTE}
    tokens = {
        "not a token": "nonsense",
        "expired": create_access_token(user.id, jwt_secret, -MINUTE),
        "other secret": create_access_token(user.id, "another-secret-of-at-least-32-bytes", MINUTE),
        "unsigned": jwt.encode(claims, None, algorithm="none"),
        "other algorithm": jwt.encode(claims, jwt_secret.ljust(64, "x"), algorithm="HS512"),
        "never expires": jwt.encode({"sub": str(user.id)}, jwt_secret, algorithm="HS256"),
        "no user": jwt.encode({"exp": claims["exp"]}, jwt_secret, algorithm="HS256"),
        "invalid user id": jwt.encode({**claims, "sub": "42"}, jwt_secret, algorithm="HS256"),
        "unknown user": create_access_token(uuid.uuid4(), jwt_secret, MINUTE),
    }

    accepted = [name for name, token in tokens.items() if (await get_me(client, token)).status_code != 401]

    assert accepted == []
    assert_not_authenticated(await get_me(client, tokens["expired"]))


async def test_a_deleted_user_is_signed_out(client: AsyncClient, session: AsyncSession, user: User) -> None:
    access_token = (await sign_in(client)).json()["access_token"]

    await session.delete(user)
    await session.commit()

    assert_not_authenticated(await get_me(client, access_token))
    assert_not_authenticated(await client.post("/refresh"))


# Refresh


async def test_refresh_returns_a_working_access_token(client: AsyncClient, user: User) -> None:
    await sign_in(client)

    response = await client.post("/refresh")

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    body = response.json()
    assert body == {"access_token": body["access_token"], "token_type": "bearer", "expires_in": 900}
    assert (await get_me(client, body["access_token"])).json()["id"] == str(user.id)
    # The refresh token stays the same until it expires
    assert "Set-Cookie" not in response.headers
    assert (await client.post("/refresh")).status_code == 200


async def test_refresh_refuses_a_missing_or_unknown_token(client: AsyncClient, user: User) -> None:
    assert_not_authenticated(await client.post("/refresh"))
    assert_not_authenticated(await client.post("/refresh", headers={"Cookie": "refresh_token=unknown"}))


async def test_refresh_refuses_an_expired_token(client: AsyncClient, session: AsyncSession, user: User) -> None:
    await sign_in(client)
    saved = (await session.exec(select(RefreshToken))).one()
    saved.expires_at = datetime.now(UTC) - MINUTE
    await session.commit()

    assert_not_authenticated(await client.post("/refresh"))


# Signout


async def test_signout_ends_only_the_session_of_this_browser(client: AsyncClient, user: User) -> None:
    first_token = (await sign_in(client)).cookies["refresh_token"]
    client.cookies.clear()
    second_token = (await sign_in(client)).cookies["refresh_token"]

    response = await client.post("/signout")

    assert response.status_code == 204
    assert "refresh_token" not in client.cookies
    # Deleted on the server too, not only in the browser
    assert_not_authenticated(await client.post("/refresh", headers={"Cookie": f"refresh_token={second_token}"}))
    other_browser = await client.post("/refresh", headers={"Cookie": f"refresh_token={first_token}"})
    assert other_browser.status_code == 200


async def test_signout_accepts_a_user_who_is_not_signed_in(client: AsyncClient) -> None:
    assert (await client.post("/signout")).status_code == 204
    unknown_token = await client.post("/signout", headers={"Cookie": "refresh_token=unknown"})
    assert unknown_token.status_code == 204
