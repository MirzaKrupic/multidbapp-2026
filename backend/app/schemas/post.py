from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.user import UserPublic


class MediaMetadata(BaseModel):
    url: str
    kind: str = "image"
    alt: str = ""


class Comment(BaseModel):
    author_id: int
    text: str
    created_at: datetime


class PostCreate(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    tags: list[str] = Field(default_factory=list, max_length=8)
    media: MediaMetadata | None = None


class PostPublic(BaseModel):
    id: str
    author: UserPublic
    text: str
    tags: list[str]
    media: MediaMetadata | None = None
    comments: list[Comment] = []
    created_at: datetime
    like_count: int = 0
    liked_by_me: bool = False


class SearchResponse(BaseModel):
    results: list[PostPublic]
    page: int
    page_size: int


class TrendingTag(BaseModel):
    tag: str
    score: int
