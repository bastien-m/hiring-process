import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, ConfigDict, EmailStr, Field, SecretStr
from pydantic_core import PydanticCustomError

from src.schemas import ApiModel

PASSWORD_MIN_LENGTH = 8
# Hashing a huge value would be slow
PASSWORD_MAX_LENGTH = 128


def check_password_characters(password: SecretStr) -> SecretStr:
    try:
        password.get_secret_value().encode()
    except UnicodeEncodeError:
        # JSON can carry broken characters ("\\ud800"), which can't be hashed
        raise PydanticCustomError("password_characters", "The password contains invalid characters") from None
    return password


def check_password_rules(password: SecretStr) -> SecretStr:
    value = password.get_secret_value()
    rules = {
        f"at least {PASSWORD_MIN_LENGTH} characters": len(value) >= PASSWORD_MIN_LENGTH,
        f"at most {PASSWORD_MAX_LENGTH} characters": len(value) <= PASSWORD_MAX_LENGTH,
        "at least 1 uppercase letter": any(character.isupper() for character in value),
        "at least 1 digit": any(character.isdecimal() for character in value),
    }
    broken_rules = [rule for rule, is_met in rules.items() if not is_met]
    if broken_rules:
        raise PydanticCustomError(
            "password_rules", "The password must have {broken_rules}", {"broken_rules": ", ".join(broken_rules)}
        )
    return password


# Two emails that only differ by case are the same login
LowercaseEmail = Annotated[EmailStr, AfterValidator(str.lower)]


class SignupRequest(ApiModel):
    email: LowercaseEmail
    password: Annotated[
        SecretStr,
        AfterValidator(check_password_characters),
        AfterValidator(check_password_rules),
        Field(
            description=f"{PASSWORD_MIN_LENGTH} to {PASSWORD_MAX_LENGTH} characters, "
            "with at least 1 uppercase letter and 1 digit"
        ),
    ]


class UserResponse(ApiModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    created_at: datetime
