from fastapi import HTTPException, status


class EmailAlreadyUsed(HTTPException):
    def __init__(self) -> None:
        super().__init__(status.HTTP_409_CONFLICT, detail="An account already exists with this email")
