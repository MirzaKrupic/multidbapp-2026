import json

from redis.asyncio import Redis


class RedisRepository:
    """Redis handles fast ephemeral state: sessions, feed caches, likes, and tag counters."""

    def __init__(self, client: Redis):
        self.client = client

    async def store_session(self, session_id: str, user_id: int, ttl_seconds: int) -> None:
        await self.client.setex(f"session:{session_id}", ttl_seconds, str(user_id))

    async def session_user_id(self, session_id: str) -> int | None:
        value = await self.client.get(f"session:{session_id}")
        return int(value) if value else None

    async def delete_session(self, session_id: str) -> None:
        await self.client.delete(f"session:{session_id}")

    async def cached_feed(self, user_id: int) -> list[str] | None:
        raw = await self.client.get(f"feed:{user_id}")
        return json.loads(raw) if raw else None

    async def cache_feed(self, user_id: int, post_ids: list[str], ttl_seconds: int = 60) -> None:
        await self.client.setex(f"feed:{user_id}", ttl_seconds, json.dumps(post_ids))

    async def like_post(self, post_id: str, user_id: int) -> int:
        liked_key = f"post:{post_id}:liked_by"
        count_key = f"post:{post_id}:likes"
        added = await self.client.sadd(liked_key, str(user_id))
        if added:
            return int(await self.client.incr(count_key))
        value = await self.client.get(count_key)
        return int(value or 0)

    async def unlike_post(self, post_id: str, user_id: int) -> int:
        liked_key = f"post:{post_id}:liked_by"
        count_key = f"post:{post_id}:likes"
        removed = await self.client.srem(liked_key, str(user_id))
        if removed:
            return max(0, int(await self.client.decr(count_key)))
        value = await self.client.get(count_key)
        return int(value or 0)

    async def like_count(self, post_id: str) -> int:
        value = await self.client.get(f"post:{post_id}:likes")
        return int(value or 0)

    async def liked_by_user(self, post_id: str, user_id: int) -> bool:
        return bool(await self.client.sismember(f"post:{post_id}:liked_by", str(user_id)))

    async def increment_trending_tags(self, tags: list[str]) -> None:
        """
        Acceptance criteria:
        - Increment a Redis sorted set when posts are created.
        - Track scores over a rolling time window, not only all-time totals.
        - Normalize tags consistently with MongoDB post storage.
        """
        # TODO(student): Increment rolling-window trending tag sorted sets.
        return None

    async def top_trending_tags(self, limit: int) -> list[tuple[str, int]]:
        """
        Acceptance criteria:
        - Return top N tags from Redis sorted sets.
        - Include integer scores and deterministic ordering for ties.
        - Expire old windows so the feature reflects recent activity.
        """
        # TODO(student): Read top trending tags from Redis.
        return []

    async def invalidate_home_feed_for_followers(self, author_id: int, follower_ids: list[int]) -> None:
        """
        Acceptance criteria:
        - When a user posts, invalidate or update each follower's cached home feed.
        - Avoid clearing unrelated users' caches.
        - Add tests that prove stale feed data is not served after posting.
        """
        # TODO(student): Invalidate Redis home-feed cache for followers of this author.
        return None
