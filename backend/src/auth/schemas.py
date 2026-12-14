from typing import Annotated, Literal

from pydantic import AfterValidator, Field, SecretStr

from src.schemas import ApiModel
from src.users.schemas import PASSWORD_MAX_LENGTH, LowercaseEmail, check_password_characters


class SigninRequest(ApiModel):
    email: LowercaseEmail
    # Not the signup rules: if they change, existing users must still be able to sign in
    password: Annotated[SecretStr, Field(max_length=PASSWORD_MAX_LENGTH), AfterValidator(check_password_characters)]


class AccessTokenResponse(ApiModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="Seconds before the access token expires")
