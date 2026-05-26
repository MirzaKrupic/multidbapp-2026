from neo4j import AsyncDriver, AsyncGraphDatabase

from app.core.config import get_settings


settings = get_settings()
neo4j_driver: AsyncDriver = AsyncGraphDatabase.driver(
    settings.neo4j_uri,
    auth=(settings.neo4j_user, settings.neo4j_password),
)


async def ensure_neo4j_constraints() -> None:
    # Neo4j mirrors the social graph so graph-shaped recommendation queries remain simple.
    async with neo4j_driver.session() as session:
        await session.run(
            "CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE"
        )
