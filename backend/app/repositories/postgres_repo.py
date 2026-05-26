from sqlalchemy import and_, delete, exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import Follow, User


class PostgresRepository:
    """PostgreSQL is the relational source of truth for users and follow edges."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_user(
        self, username: str, email: str, password_hash: str, display_name: str
    ) -> User:
        user = User(
            username=username.lower(),
            email=email.lower(),
            password_hash=password_hash,
            display_name=display_name,
        )
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def get_user_by_username(self, username: str) -> User | None:
        result = await self.session.execute(
            select(User).where(User.username == username.lower())
        )
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def list_users(self, current_user_id: int | None = None) -> list[User]:
        stmt = select(User).order_by(User.username)
        if current_user_id:
            stmt = stmt.where(User.id != current_user_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_profile(self, user: User, display_name: str | None, bio: str | None) -> User:
        if display_name is not None:
            user.display_name = display_name
        if bio is not None:
            user.bio = bio
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def follow(self, follower_id: int, followed_id: int) -> bool:
        if follower_id == followed_id:
            return False
        existing = await self.session.execute(
            select(Follow).where(
                and_(Follow.follower_id == follower_id, Follow.followed_id == followed_id)
            )
        )
        if existing.scalar_one_or_none():
            return False
        self.session.add(Follow(follower_id=follower_id, followed_id=followed_id))
        await self.session.commit()
        return True

    async def unfollow(self, follower_id: int, followed_id: int) -> bool:
        result = await self.session.execute(
            delete(Follow)
            .where(and_(Follow.follower_id == follower_id, Follow.followed_id == followed_id))
            .returning(Follow.id)
        )
        await self.session.commit()
        return result.scalar_one_or_none() is not None

    async def is_following(self, follower_id: int, followed_id: int) -> bool:
        result = await self.session.execute(
            select(
                exists().where(
                    and_(Follow.follower_id == follower_id, Follow.followed_id == followed_id)
                )
            )
        )
        return bool(result.scalar())

    async def followed_user_ids(self, user_id: int) -> list[int]:
        result = await self.session.execute(
            select(Follow.followed_id).where(Follow.follower_id == user_id)
        )
        return list(result.scalars().all())

    async def followers_of(self, user_id: int) -> list[int]:
        result = await self.session.execute(
            select(Follow.follower_id).where(Follow.followed_id == user_id)
        )
        return list(result.scalars().all())

    async def users_by_ids(self, user_ids: list[int]) -> list[User]:
        if not user_ids:
            return []
        result = await self.session.execute(select(User).where(User.id.in_(user_ids)))
        users = list(result.scalars().all())
        return sorted(users, key=lambda user: user_ids.index(user.id))

    async def mutual_follows(self, user_id: int) -> list[User]:
        """
        Acceptance criteria:
        - Return users where current_user follows them and they follow current_user.
        - Use a single SQL self-join over the follows table.
        - Include a focused repository test covering asymmetric and mutual follows.
        """
        # TODO(student): Implement mutual follows with a single SQL join in PostgreSQL.
        return []
