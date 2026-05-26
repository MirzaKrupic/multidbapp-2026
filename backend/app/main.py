from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.mongo import ensure_mongo_indexes, mongo_client
from app.core.neo4j import ensure_neo4j_constraints, neo4j_driver
from app.core.redis import redis_client
from app.routers import auth, posts, suggestions, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ensure_mongo_indexes()
    await ensure_neo4j_constraints()
    yield
    mongo_client.close()
    await redis_client.aclose()
    await neo4j_driver.close()


app = FastAPI(
    title="Polyglot Social API",
    description="A teaching app showing PostgreSQL, MongoDB, Redis, and Neo4j working together.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(posts.router, prefix="/api")
app.include_router(suggestions.router, prefix="/api")


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
