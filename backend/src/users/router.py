from fastapi import APIRouter, status

from src.database import SessionDep
from src.schemas import ErrorResponse
from src.users import service
from src.users.schemas import SignupRequest, UserResponse

router = APIRouter(tags=["users"])


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_409_CONFLICT: {"model": ErrorResponse, "description": "Email already used"}},
)
async def signup(data: SignupRequest, session: SessionDep) -> UserResponse:
    user = await service.create_user(session, email=data.email, password=data.password)
    return UserResponse.model_validate(user)
