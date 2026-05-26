from fastapi import APIRouter, Depends, HTTPException, Query

from app.models.user import User
from app.repositories.mongo_repo import MongoPostRepository
from app.repositories.postgres_repo import PostgresRepository
from app.repositories.redis_repo import RedisRepository
from app.schemas.post import PostCreate, PostPublic, SearchResponse, TrendingTag
from app.services.dependencies import current_user, mongo_repo, postgres_repo, redis_repo
from app.services.serializers import post_public, posts_public

router = APIRouter(prefix="/posts", tags=["posts"])


@router.post("", response_model=PostPublic, status_code=201)
async def create_post(
    payload: PostCreate,
    user: User = Depends(current_user),
    mongo: MongoPostRepository = Depends(mongo_repo),
    pg: PostgresRepository = Depends(postgres_repo),
    redis: RedisRepository = Depends(redis_repo),
) -> PostPublic:
    post = await mongo.create_post(user.id, payload.text, payload.tags, payload.media)
    await redis.increment_trending_tags(post["tags"])
    follower_ids = await pg.followers_of(user.id)
    await redis.invalidate_home_feed_for_followers(user.id, follower_ids)
    serialized = await post_public(pg, redis, post, user.id)
    assert serialized is not None
    return serialized


@router.get("/feed", response_model=list[PostPublic])
async def home_feed(
    user: User = Depends(current_user),
    mongo: MongoPostRepository = Depends(mongo_repo),
    pg: PostgresRepository = Depends(postgres_repo),
    redis: RedisRepository = Depends(redis_repo),
) -> list[PostPublic]:
    followed_ids = await pg.followed_user_ids(user.id)
    author_ids = [user.id, *followed_ids]
    cached_ids = await redis.cached_feed(user.id)
    if cached_ids:
        documents = []
        for post_id in cached_ids:
            document = await mongo.get_post(post_id)
            if document:
                documents.append(document)
    else:
        documents = await mongo.posts_by_authors(author_ids)
        await redis.cache_feed(user.id, [str(document["_id"]) for document in documents])
    return await posts_public(pg, redis, documents, user.id)


@router.get("/recent", response_model=list[PostPublic])
async def recent_posts(
    user: User = Depends(current_user),
    mongo: MongoPostRepository = Depends(mongo_repo),
    pg: PostgresRepository = Depends(postgres_repo),
    redis: RedisRepository = Depends(redis_repo),
) -> list[PostPublic]:
    documents = await mongo.recent_posts()
    return await posts_public(pg, redis, documents, user.id)


@router.get("/user/{user_id}", response_model=list[PostPublic])
async def user_posts(
    user_id: int,
    user: User = Depends(current_user),
    mongo: MongoPostRepository = Depends(mongo_repo),
    pg: PostgresRepository = Depends(postgres_repo),
    redis: RedisRepository = Depends(redis_repo),
) -> list[PostPublic]:
    documents = await mongo.posts_for_author(user_id)
    return await posts_public(pg, redis, documents, user.id)


@router.delete("/{post_id}", status_code=204)
async def delete_post(
    post_id: str,
    user: User = Depends(current_user),
    mongo: MongoPostRepository = Depends(mongo_repo),
) -> None:
    deleted = await mongo.delete_post(post_id, user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Post not found")


@router.post("/{post_id}/like", response_model=dict[str, int])
async def like_post(
    post_id: str,
    user: User = Depends(current_user),
    mongo: MongoPostRepository = Depends(mongo_repo),
    redis: RedisRepository = Depends(redis_repo),
) -> dict[str, int]:
    if not await mongo.get_post(post_id):
        raise HTTPException(status_code=404, detail="Post not found")
    return {"like_count": await redis.like_post(post_id, user.id)}


@router.delete("/{post_id}/like", response_model=dict[str, int])
async def unlike_post(
    post_id: str,
    user: User = Depends(current_user),
    redis: RedisRepository = Depends(redis_repo),
) -> dict[str, int]:
    return {"like_count": await redis.unlike_post(post_id, user.id)}


@router.get("/search", response_model=SearchResponse)
async def search_posts(
    q: str = Query(min_length=1),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    user: User = Depends(current_user),
    mongo: MongoPostRepository = Depends(mongo_repo),
    pg: PostgresRepository = Depends(postgres_repo),
    redis: RedisRepository = Depends(redis_repo),
) -> SearchResponse:
    """
    Acceptance criteria:
    - Search post text and tags using MongoDB full-text search.
    - Paginate results and sort newest first.
    - Return the same post response shape as the feed.
    """
    # TODO(student): Call the completed MongoDB full-text search implementation.
    documents = await mongo.search_posts(q, page, page_size)
    return SearchResponse(
        results=await posts_public(pg, redis, documents, user.id),
        page=page,
        page_size=page_size,
    )


@router.get("/trending-tags", response_model=list[TrendingTag])
async def trending_tags(
    limit: int = Query(10, ge=1, le=25),
    redis: RedisRepository = Depends(redis_repo),
) -> list[TrendingTag]:
    """
    Acceptance criteria:
    - Return top N tags from Redis sorted-set windows.
    - Include scores and stable ordering.
    - Reflect recent post creation after the increment hook is implemented.
    """
    # TODO(student): Return Redis-backed rolling-window trending tags.
    tags = await redis.top_trending_tags(limit)
    return [TrendingTag(tag=tag, score=score) for tag, score in tags]
