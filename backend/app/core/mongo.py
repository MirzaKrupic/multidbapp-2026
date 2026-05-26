from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import get_settings


settings = get_settings()
mongo_client = AsyncIOMotorClient(settings.mongodb_uri)
mongo_db: AsyncIOMotorDatabase = mongo_client[settings.mongodb_db]


async def ensure_mongo_indexes() -> None:
    # MongoDB stores flexible post documents: tags, media metadata, and embedded comments
    # can evolve without forcing relational schema migrations.
    await mongo_db.posts.create_index([("author_id", 1), ("created_at", -1)])
    await mongo_db.posts.create_index([("tags", 1)])
    # TODO(student): Add a text index covering post content and tags for the search exercise.
