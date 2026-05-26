from typing import Any

from app.models.user import User
from app.repositories.postgres_repo import PostgresRepository
from app.repositories.redis_repo import RedisRepository
from app.schemas.post import PostPublic
from app.schemas.user import UserPublic


async def user_public(pg: PostgresRepository, user: User, viewer_id: int | None = None) -> UserPublic:
    is_following = False
    if viewer_id and viewer_id != user.id:
        is_following = await pg.is_following(viewer_id, user.id)
    return UserPublic(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        bio=user.bio,
        created_at=user.created_at,
        is_following=is_following,
    )


async def post_public(
    pg: PostgresRepository,
    redis: RedisRepository,
    document: dict[str, Any],
    viewer_id: int,
) -> PostPublic | None:
    author = await pg.get_user_by_id(document["author_id"])
    if not author:
        return None
    post_id = str(document["_id"])
    return PostPublic(
        id=post_id,
        author=await user_public(pg, author, viewer_id),
        text=document["text"],
        tags=document.get("tags", []),
        media=document.get("media"),
        comments=document.get("comments", []),
        created_at=document["created_at"],
        like_count=await redis.like_count(post_id),
        liked_by_me=await redis.liked_by_user(post_id, viewer_id),
    )


async def posts_public(
    pg: PostgresRepository,
    redis: RedisRepository,
    documents: list[dict[str, Any]],
    viewer_id: int,
) -> list[PostPublic]:
    serialized: list[PostPublic] = []
    for document in documents:
        post = await post_public(pg, redis, document, viewer_id)
        if post:
            serialized.append(post)
    return serialized
