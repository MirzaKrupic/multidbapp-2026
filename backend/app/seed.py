import asyncio
import random

from sqlalchemy import delete

from app.core.mongo import ensure_mongo_indexes, mongo_db
from app.core.neo4j import ensure_neo4j_constraints, neo4j_driver
from app.core.postgres import AsyncSessionLocal
from app.core.redis import redis_client
from app.core.security import hash_password
from app.models.user import Follow, User
from app.repositories.mongo_repo import MongoPostRepository
from app.repositories.neo4j_repo import Neo4jRepository
from app.repositories.postgres_repo import PostgresRepository


USERS = [
    ("ada", "Ada Lovelace", "Computing notes, math, and systems thinking."),
    ("grace", "Grace Hopper", "Compilers, debugging, and clear explanations."),
    ("katherine", "Katherine Johnson", "Orbital mechanics and careful checking."),
    ("alan", "Alan Turing", "Algorithms, puzzles, and machine intelligence."),
    ("hedy", "Hedy Lamarr", "Wireless ideas and creative engineering."),
    ("donald", "Donald Knuth", "Typesetting, algorithms, and literate programs."),
    ("barbara", "Barbara Liskov", "Abstractions and dependable distributed systems."),
    ("margaret", "Margaret Hamilton", "Software reliability and flight systems."),
    ("tim", "Tim Berners-Lee", "Open web standards and linked information."),
    ("radia", "Radia Perlman", "Networks, bridges, and practical protocols."),
]

TEXTS = [
    "Sketching how a feed cache should behave when the graph changes.",
    "Document stores make this post shape pleasant: text, tags, media, comments.",
    "A single uniqueness constraint saves a surprising amount of application code.",
    "Graph queries are much clearer when follow edges are first-class relationships.",
    "Cache invalidation is where the system design conversation becomes real.",
    "Indexes are not decoration; they are part of the feature contract.",
    "Async IO keeps the API responsive while each datastore does its own job.",
    "A seed dataset makes debugging social features much less abstract.",
    "The best demo apps make the architecture visible in the folder structure.",
    "Relational integrity belongs close to the data that needs it.",
]

TAGS = ["databases", "postgres", "mongodb", "redis", "neo4j", "systems", "teaching", "fastapi"]


async def main() -> None:
    await ensure_mongo_indexes()
    await ensure_neo4j_constraints()
    await redis_client.flushdb()
    await mongo_db.posts.delete_many({})

    async with AsyncSessionLocal() as session:
        await session.execute(delete(Follow))
        await session.execute(delete(User))
        await session.commit()

        pg = PostgresRepository(session)
        graph = Neo4jRepository(neo4j_driver)
        mongo = MongoPostRepository(mongo_db)

        created: list[User] = []
        for username, display_name, bio in USERS:
            user = await pg.create_user(
                username=username,
                email=f"{username}@example.edu",
                password_hash=hash_password("password123"),
                display_name=display_name,
            )
            user.bio = bio
            await session.commit()
            await session.refresh(user)
            await graph.merge_user(user.id, user.username, user.display_name)
            created.append(user)

        follow_pairs = [
            ("ada", "grace"), ("ada", "alan"), ("ada", "barbara"),
            ("grace", "ada"), ("grace", "margaret"), ("grace", "radia"),
            ("katherine", "ada"), ("katherine", "margaret"), ("alan", "ada"),
            ("hedy", "radia"), ("donald", "barbara"), ("barbara", "donald"),
            ("margaret", "grace"), ("tim", "radia"), ("radia", "tim"),
            ("radia", "hedy"), ("barbara", "ada"), ("alan", "tim"),
        ]
        by_username = {user.username: user for user in created}
        for follower, followed in follow_pairs:
            await pg.follow(by_username[follower].id, by_username[followed].id)
            await graph.follow(by_username[follower].id, by_username[followed].id)

        random.seed(26)
        for index in range(30):
            author = created[index % len(created)]
            tags = random.sample(TAGS, k=3)
            await mongo.create_post(
                author_id=author.id,
                text=f"{TEXTS[index % len(TEXTS)]} Example post {index + 1}.",
                tags=tags,
                media=None,
            )

    await redis_client.aclose()
    await neo4j_driver.close()
    print("Seeded 10 users, follow graph, and 30 posts. Login password: password123")


if __name__ == "__main__":
    asyncio.run(main())
