from collections.abc import AsyncIterator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.mongo import mongo_db
from app.core.neo4j import neo4j_driver
from app.core.postgres import get_session
from app.core.redis import redis_client
from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.mongo_repo import MongoPostRepository
from app.repositories.neo4j_repo import Neo4jRepository
from app.repositories.postgres_repo import PostgresRepository
from app.repositories.redis_repo import RedisRepository

bearer = HTTPBearer()


async def postgres_repo(
    session: AsyncSession = Depends(get_session),
) -> AsyncIterator[PostgresRepository]:
    yield PostgresRepository(session)


async def mongo_repo() -> MongoPostRepository:
    return MongoPostRepository(mongo_db)


async def redis_repo() -> RedisRepository:
    return RedisRepository(redis_client)


async def neo4j_repo() -> Neo4jRepository:
    return Neo4jRepository(neo4j_driver)


async def current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    pg: PostgresRepository = Depends(postgres_repo),
    redis: RedisRepository = Depends(redis_repo),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
    )
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
        session_id = payload["sid"]
    except (InvalidTokenError, KeyError, ValueError):
        raise unauthorized
    session_user_id = await redis.session_user_id(session_id)
    if session_user_id != user_id:
        raise unauthorized
    user = await pg.get_user_by_id(user_id)
    if not user:
        raise unauthorized
    return user
