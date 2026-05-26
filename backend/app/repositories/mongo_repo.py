from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.schemas.post import MediaMetadata


class MongoPostRepository:
    """MongoDB stores flexible post documents with nested media and comments."""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.posts

    async def create_post(
        self,
        author_id: int,
        text: str,
        tags: list[str],
        media: MediaMetadata | None,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        document = {
            "author_id": author_id,
            "text": text,
            "tags": [tag.lower().strip("# ") for tag in tags if tag.strip("# ")],
            "media": media.model_dump() if media else None,
            "comments": [],
            "created_at": now,
        }
        result = await self.collection.insert_one(document)
        document["_id"] = result.inserted_id
        return document

    async def get_post(self, post_id: str) -> dict[str, Any] | None:
        if not ObjectId.is_valid(post_id):
            return None
        return await self.collection.find_one({"_id": ObjectId(post_id)})

    async def delete_post(self, post_id: str, author_id: int) -> bool:
        if not ObjectId.is_valid(post_id):
            return False
        result = await self.collection.delete_one({"_id": ObjectId(post_id), "author_id": author_id})
        return result.deleted_count == 1

    async def posts_by_authors(self, author_ids: list[int], limit: int = 50) -> list[dict[str, Any]]:
        if not author_ids:
            return []
        cursor = (
            self.collection.find({"author_id": {"$in": author_ids}})
            .sort("created_at", -1)
            .limit(limit)
        )
        return await cursor.to_list(length=limit)

    async def posts_for_author(self, author_id: int, limit: int = 30) -> list[dict[str, Any]]:
        cursor = self.collection.find({"author_id": author_id}).sort("created_at", -1).limit(limit)
        return await cursor.to_list(length=limit)

    async def recent_posts(self, limit: int = 50) -> list[dict[str, Any]]:
        cursor = self.collection.find({}).sort("created_at", -1).limit(limit)
        return await cursor.to_list(length=limit)

    async def search_posts(self, query: str, page: int, page_size: int) -> list[dict[str, Any]]:
        """
        Acceptance criteria:
        - Use a MongoDB text index over post text and tags.
        - Return paginated matches sorted by recency.
        - Support empty-result responses without errors.
        """
        # TODO(student): Implement MongoDB full-text search. Requires a text index on text/tags.
        return []
