# Polyglot Social

A small social network for a Database Systems course. The code intentionally shows polyglot persistence: each datastore has one clear responsibility, and database boundaries are separated into repository modules.

## Architecture

```text
Browser
  |
  v
nginx frontend container
  | serves static HTML/CSS/JS
  | proxies /api
  v
FastAPI backend
  |-- PostgreSQL: users, credentials, follow join table
  |-- MongoDB: posts, tags, media metadata, embedded comments
  |-- Redis: JWT session state, feed cache, like counters, trending tag TODO
  `-- Neo4j: mirrored follow graph for recommendations
```

## Database Responsibilities

| Database | Responsibility | Why this database |
| --- | --- | --- |
| PostgreSQL | Users, password hashes, and `follows` join table | Relational constraints enforce unique users, foreign keys, and no duplicate follow edges. |
| MongoDB | Posts, tags, optional media metadata, embedded comments | Post documents have nested, flexible shape that can evolve without a relational migration for every content variant. |
| Redis | Session/token validation, feed cache, like counters, trending tag stubs | Fast key-value and sorted-set operations fit ephemeral state and counters. |
| Neo4j | Mirrored social graph | Follow relationships become natural graph traversals for friends-of-friends and network suggestions. |

## Run

```bash
cp .env.example .env
docker compose up --build
```

The backend runs Alembic migrations automatically before starting Uvicorn.

## Seed Data

After the stack is healthy:

```bash
docker compose exec backend python -m app.seed
```

This creates 10 users, follow relationships in PostgreSQL and Neo4j, and 30 MongoDB posts. All seeded users use password `password123`; for example, username `ada`.

## Service URLs

| Service | URL |
| --- | --- |
| Frontend | http://localhost:8088 |
| FastAPI docs | http://localhost:8000/docs |
| Backend health | http://localhost:8000/api/health |
| Neo4j Browser | http://localhost:7474 |
| PostgreSQL | localhost:5432 |
| MongoDB | localhost:27017 |
| Redis | localhost:6379 |

## Code Map

- `backend/app/routers`: HTTP endpoints and request/response schemas.
- `backend/app/repositories/postgres_repo.py`: relational source of truth.
- `backend/app/repositories/mongo_repo.py`: post documents and MongoDB search TODO.
- `backend/app/repositories/redis_repo.py`: sessions, feed cache, likes, trending TODO.
- `backend/app/repositories/neo4j_repo.py`: mirrored graph and recommendation TODO.
- `frontend`: dependency-free static HTML/CSS/JS served by nginx.

## Student Tasks

All exercise stubs are findable with:

```bash
grep -R "TODO(student)" -n backend
```

1. PostgreSQL mutual follows / friends query
   Acceptance criteria: return users who follow each other with the authenticated user; use one SQL self-join over `follows`; include a repository test covering asymmetric and mutual follows.

2. MongoDB full-text search
   Acceptance criteria: add a text index over post content and tags; return paginated results sorted by recency; handle empty result pages cleanly.

3. Redis trending tags
   Acceptance criteria: increment a sorted-set window when posts are created; expose top N tags with scores; expire old windows so results reflect recent activity.

4. Neo4j people you may know
   Acceptance criteria: find friends-of-friends not already followed; exclude the current user; rank by shared connection count.

5. Cross-DB feed cache invalidation
   Acceptance criteria: when a followed user posts, invalidate or update only the followers' cached home feeds; add a test proving stale cached feeds are not served.

## Teaching Notes

The application works with the TODOs left incomplete: those endpoints return empty placeholder data. This keeps the stack runnable while making the missing behavior explicit for students.

## Additional Documentation

- [App Explanation](APP_EXPLANATION.md): detailed walkthrough of the architecture, code layout, database roles, and request flows.
- [Student Task Guide](STUDENT_TASK_GUIDE.md): exact implementation guide for each student TODO, including files, suggested queries, and manual tests.
