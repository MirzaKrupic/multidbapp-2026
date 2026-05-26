from datetime import datetime

from pydantic import BaseModel


class UserPublic(BaseModel):
    id: int
    username: str
    display_name: str
    bio: str = ""
    created_at: datetime
    is_following: bool = False


class ProfileUpdate(BaseModel):
    display_name: str | None = None
    bio: str | None = None
