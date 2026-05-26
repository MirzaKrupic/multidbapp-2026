from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.neo4j_repo import Neo4jRepository
from app.repositories.postgres_repo import PostgresRepository
from app.repositories.redis_repo import RedisRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserPublic
from app.services.dependencies import current_user, neo4j_repo, postgres_repo, redis_repo

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    pg: PostgresRepository = Depends(postgres_repo),
    redis: RedisRepository = Depends(redis_repo),
    graph: Neo4jRepository = Depends(neo4j_repo),
) -> TokenResponse:
    try:
        user = await pg.create_user(
            username=payload.username,
            email=str(payload.email),
            password_hash=hash_password(payload.password),
            display_name=payload.display_name,
        )
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Username or email already exists")

    await graph.merge_user(user.id, user.username, user.display_name)
    token, session_id = create_access_token(user.id)
    await redis.store_session(session_id, user.id, get_settings().access_token_minutes * 60)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    pg: PostgresRepository = Depends(postgres_repo),
    redis: RedisRepository = Depends(redis_repo),
) -> TokenResponse:
    user = await pg.get_user_by_username(payload.username)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token, session_id = create_access_token(user.id)
    await redis.store_session(session_id, user.id, get_settings().access_token_minutes * 60)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserPublic)
async def me(user: User = Depends(current_user)) -> UserPublic:
    return UserPublic(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        bio=user.bio,
        created_at=user.created_at,
    )
