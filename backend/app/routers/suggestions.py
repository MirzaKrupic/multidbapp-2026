from fastapi import APIRouter, Depends, Query

from app.models.user import User
from app.repositories.mongo_repo import MongoPostRepository
from app.repositories.neo4j_repo import Neo4jRepository
from app.repositories.postgres_repo import PostgresRepository
from app.repositories.redis_repo import RedisRepository
from app.schemas.post import PostPublic
from app.schemas.user import UserPublic
from app.services.dependencies import current_user, mongo_repo, neo4j_repo, postgres_repo, redis_repo
from app.services.serializers import posts_public, user_public

router = APIRouter(prefix="/suggestions", tags=["suggestions"])


@router.get("/people", response_model=list[UserPublic])
async def people_you_may_know(
    limit: int = Query(5, ge=1, le=20),
    user: User = Depends(current_user),
    pg: PostgresRepository = Depends(postgres_repo),
    graph: Neo4jRepository = Depends(neo4j_repo),
) -> list[UserPublic]:
    """
    Acceptance criteria:
    - Use Neo4j to find friends-of-friends not already followed by the user.
    - Rank by shared connection count.
    - Exclude the current user and existing direct follows.
    """
    # TODO(student): Convert Neo4j recommendation rows into user response objects.
    rows = await graph.people_you_may_know(user.id, limit)
    users = await pg.users_by_ids([row["id"] for row in rows])
    return [await user_public(pg, candidate, user.id) for candidate in users]


@router.get("/posts", response_model=list[PostPublic])
async def suggested_posts_from_network(
    user: User = Depends(current_user),
    graph: Neo4jRepository = Depends(neo4j_repo),
    mongo: MongoPostRepository = Depends(mongo_repo),
    pg: PostgresRepository = Depends(postgres_repo),
    redis: RedisRepository = Depends(redis_repo),
) -> list[PostPublic]:
    author_ids = await graph.network_post_author_ids(user.id)
    documents = await mongo.posts_by_authors(author_ids, limit=20)
    return await posts_public(pg, redis, documents, user.id)
