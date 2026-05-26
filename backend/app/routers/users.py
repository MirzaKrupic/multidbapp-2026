from fastapi import APIRouter, Depends, HTTPException

from app.models.user import User
from app.repositories.neo4j_repo import Neo4jRepository
from app.repositories.postgres_repo import PostgresRepository
from app.schemas.user import ProfileUpdate, UserPublic
from app.services.dependencies import current_user, neo4j_repo, postgres_repo
from app.services.serializers import user_public

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserPublic])
async def list_users(
    user: User = Depends(current_user),
    pg: PostgresRepository = Depends(postgres_repo),
) -> list[UserPublic]:
    users = await pg.list_users(current_user_id=user.id)
    return [await user_public(pg, candidate, user.id) for candidate in users]


@router.get("/{username}", response_model=UserPublic)
async def get_profile(
    username: str,
    user: User = Depends(current_user),
    pg: PostgresRepository = Depends(postgres_repo),
) -> UserPublic:
    profile = await pg.get_user_by_username(username)
    if not profile:
        raise HTTPException(status_code=404, detail="User not found")
    return await user_public(pg, profile, user.id)


@router.patch("/me", response_model=UserPublic)
async def update_me(
    payload: ProfileUpdate,
    user: User = Depends(current_user),
    pg: PostgresRepository = Depends(postgres_repo),
    graph: Neo4jRepository = Depends(neo4j_repo),
) -> UserPublic:
    updated = await pg.update_profile(user, payload.display_name, payload.bio)
    await graph.merge_user(updated.id, updated.username, updated.display_name)
    return await user_public(pg, updated, user.id)


@router.post("/{user_id}/follow", status_code=204)
async def follow_user(
    user_id: int,
    user: User = Depends(current_user),
    pg: PostgresRepository = Depends(postgres_repo),
    graph: Neo4jRepository = Depends(neo4j_repo),
) -> None:
    target = await pg.get_user_by_id(user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    created = await pg.follow(user.id, user_id)
    if created:
        await graph.merge_user(user.id, user.username, user.display_name)
        await graph.merge_user(target.id, target.username, target.display_name)
        await graph.follow(user.id, user_id)


@router.delete("/{user_id}/follow", status_code=204)
async def unfollow_user(
    user_id: int,
    user: User = Depends(current_user),
    pg: PostgresRepository = Depends(postgres_repo),
    graph: Neo4jRepository = Depends(neo4j_repo),
) -> None:
    await pg.unfollow(user.id, user_id)
    await graph.unfollow(user.id, user_id)


@router.get("/me/mutuals", response_model=list[UserPublic])
async def mutual_follows(
    user: User = Depends(current_user),
    pg: PostgresRepository = Depends(postgres_repo),
) -> list[UserPublic]:
    """
    Acceptance criteria:
    - Return users who mutually follow the authenticated user.
    - Implement the repository with one SQL join, not repeated application filtering.
    - Add a UI affordance or documented curl example for checking the endpoint.
    """
    # TODO(student): Wire PostgreSQL mutual follows after implementing the repository query.
    mutuals = await pg.mutual_follows(user.id)
    return [await user_public(pg, candidate, user.id) for candidate in mutuals]
