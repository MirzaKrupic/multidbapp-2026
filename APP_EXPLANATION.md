# App Explanation

This project is a small social network built to demonstrate polyglot persistence: one application uses multiple databases, and each database is chosen because its data model fits a specific part of the product.

The goal is not to build the largest possible social app. The goal is to make database design decisions visible in the code.

## What The App Does

Users can:

- Register and log in.
- Create posts with text and tags.
- Read a home feed.
- Read recent posts.
- Like posts.
- Follow and unfollow other users.
- View profile and suggestion screens.

The app is intentionally split so each major feature maps to one database responsibility.

## Runtime Architecture

```text
Browser
  |
  | static HTML/CSS/JS
  v
frontend container: nginx
  |
  | proxies /api/*
  v
backend container: FastAPI
  |
  |-- PostgreSQL: users, credentials, follows
  |-- MongoDB: posts, tags, media metadata, embedded comments
  |-- Redis: sessions, feed cache, likes, TODO trending tags
  `-- Neo4j: mirrored follow graph, TODO recommendations
```

The frontend is plain HTML, CSS, and vanilla JavaScript. It has no npm install step and no frontend build tool. nginx serves the files and proxies `/api` requests to the backend container, so the browser talks to one origin.

The backend is FastAPI. It exposes JSON API endpoints under `/api`.

## Containers

`docker-compose.yml` starts:

- `frontend`: nginx serving static files.
- `backend`: FastAPI app running Uvicorn.
- `postgres`: relational database.
- `mongodb`: document database.
- `redis`: cache and ephemeral state.
- `neo4j`: graph database.

The backend waits for the databases to become healthy before starting. On startup, the backend runs Alembic migrations for PostgreSQL.

## Backend Code Map

```text
backend/app
  core/
    config.py        environment settings
    postgres.py      SQLAlchemy async engine/session
    mongo.py         Motor client and Mongo indexes
    redis.py         Redis async client
    neo4j.py         Neo4j async driver and constraints
    security.py      password hashing and JWT helpers

  models/
    user.py          SQLAlchemy User and Follow tables

  schemas/
    auth.py          auth request/response Pydantic schemas
    user.py          user response/update schemas
    post.py          post/search/tag schemas

  repositories/
    postgres_repo.py PostgreSQL queries and writes
    mongo_repo.py    MongoDB post document operations
    redis_repo.py    sessions, likes, feed cache, TODO tag/cache work
    neo4j_repo.py    graph mirror and TODO graph recommendations

  routers/
    auth.py          register, login, current user
    users.py         profiles, follow/unfollow, mutuals TODO endpoint
    posts.py         create/read/delete posts, likes, search TODO, tags TODO
    suggestions.py   suggestions endpoints

  services/
    dependencies.py  FastAPI dependency injection
    serializers.py   converts DB records/documents into response schemas

  seed.py            sample data across all databases
```

## Frontend Code Map

```text
frontend/
  index.html         static shell with navigation and app root
  styles.css         full hand-written responsive UI
  nginx.conf         static serving and /api reverse proxy
  js/
    api.js           fetch wrapper and token storage
    auth.js          login/register route rendering
    feed.js          feed, recent posts, compose, likes
    sidebar.js       suggestions and trending tag panels
    main.js          hash router and auth-aware rendering
    ui.js            shared formatting, skeletons, toasts
```

The frontend uses hash routes:

- `#login`
- `#register`
- `#feed`
- `#recent`
- `#compose`
- `#profile`
- `#suggestions`

Only the current route is rendered. For example, the compose form is not present in the DOM when the user is logged out.

## Database Responsibilities

| Database | Stores | Why |
| --- | --- | --- |
| PostgreSQL | Users, password hashes, follows | This data needs uniqueness, foreign keys, and relational integrity. |
| MongoDB | Posts, tags, media metadata, embedded comments | Posts are flexible documents with nested fields. |
| Redis | Sessions, like counters, feed cache, TODO trending tags | This data is fast, ephemeral, counter-heavy, or cache-shaped. |
| Neo4j | Mirrored social graph | Follow relationships are naturally traversed as graph paths. |

## PostgreSQL Role

PostgreSQL is the source of truth for identity and follow relationships.

Files:

- `backend/app/models/user.py`
- `backend/app/repositories/postgres_repo.py`
- `backend/alembic/versions/0001_initial.py`

Tables:

- `users`
- `follows`

Important constraints:

- `users.username` is unique.
- `users.email` is unique.
- `follows.follower_id` references `users.id`.
- `follows.followed_id` references `users.id`.
- `(follower_id, followed_id)` is unique, preventing duplicate follows.

Example feature path: following a user

```text
POST /api/users/{user_id}/follow
  -> routers/users.py
  -> PostgresRepository.follow()
  -> INSERT follows row in PostgreSQL
  -> Neo4jRepository.follow()
  -> MERGE graph edge in Neo4j
```

PostgreSQL remains authoritative. Neo4j mirrors the edge for graph traversal.

## MongoDB Role

MongoDB stores posts as documents.

Files:

- `backend/app/core/mongo.py`
- `backend/app/repositories/mongo_repo.py`
- `backend/app/routers/posts.py`

Post documents look like this:

```json
{
  "_id": "ObjectId",
  "author_id": 1,
  "text": "Example post",
  "tags": ["postgres", "redis"],
  "media": null,
  "comments": [],
  "created_at": "datetime"
}
```

MongoDB is a good fit here because comments, tags, and optional media metadata can live naturally inside the post document.

Example feature path: creating a post

```text
POST /api/posts
  -> routers/posts.py
  -> MongoPostRepository.create_post()
  -> INSERT document into MongoDB
  -> RedisRepository.increment_trending_tags() TODO
  -> RedisRepository.invalidate_home_feed_for_followers() TODO
```

## Redis Role

Redis stores state that is fast and disposable.

Files:

- `backend/app/core/redis.py`
- `backend/app/repositories/redis_repo.py`

Current implemented Redis usage:

- `session:{session_id}` stores the authenticated user id for JWT session validation.
- `feed:{user_id}` stores cached home feed post ids.
- `post:{post_id}:likes` stores a like counter.
- `post:{post_id}:liked_by` stores user ids that liked a post.

Redis is not the long-term source of truth for posts or users. It speeds up reads and supports counters/session checks.

Example feature path: liking a post

```text
POST /api/posts/{post_id}/like
  -> routers/posts.py
  -> MongoPostRepository.get_post() checks the post exists
  -> RedisRepository.like_post()
  -> SADD post:{post_id}:liked_by user_id
  -> INCR post:{post_id}:likes
```

## Neo4j Role

Neo4j stores a mirrored social graph.

Files:

- `backend/app/core/neo4j.py`
- `backend/app/repositories/neo4j_repo.py`
- `backend/app/routers/suggestions.py`

Graph shape:

```text
(:User {id, username, display_name})-[:FOLLOWS]->(:User {id, username, display_name})
```

The graph is updated when:

- a user registers,
- a user follows someone,
- a user unfollows someone,
- a user updates profile fields mirrored to Neo4j.

Neo4j is used for graph-shaped queries, especially friends-of-friends recommendations.

## Authentication Flow

Registration:

```text
POST /api/auth/register
  -> hash password
  -> create user in PostgreSQL
  -> create user node in Neo4j
  -> create JWT
  -> store JWT session id in Redis
  -> return access token
```

Login:

```text
POST /api/auth/login
  -> find user in PostgreSQL
  -> verify password
  -> create JWT
  -> store JWT session id in Redis
  -> return access token
```

Authenticated request:

```text
Browser sends Authorization: Bearer <token>
  -> FastAPI decodes JWT
  -> extracts user id and session id
  -> checks session:{session_id} in Redis
  -> loads user from PostgreSQL
```

This means a valid JWT alone is not enough. The session id inside the JWT must also exist in Redis.

## Feed Flow

Home feed:

```text
GET /api/posts/feed
  -> get followed user ids from PostgreSQL
  -> include current user's id
  -> check Redis feed cache
  -> if cache exists, load posts by cached Mongo ids
  -> if cache misses, query MongoDB posts by author ids
  -> store post ids in Redis feed cache
  -> serialize posts with authors and like counts
```

The current cache invalidation behavior is intentionally incomplete. Students implement the invalidation task.

## Serialization

The app does not return raw database objects.

`backend/app/services/serializers.py` converts:

- SQLAlchemy `User` rows into `UserPublic`.
- MongoDB post documents into `PostPublic`.

During post serialization, the backend also:

- loads the author from PostgreSQL,
- gets like counts from Redis,
- checks whether the current user liked the post.

This shows that a single API response may combine data from multiple databases.

## Seed Data

Run:

```bash
docker compose exec backend python -m app.seed
```

The seed script:

- clears Redis,
- clears MongoDB posts,
- clears PostgreSQL users/follows,
- creates 10 users,
- mirrors users to Neo4j,
- creates follow relationships in PostgreSQL and Neo4j,
- creates 30 posts in MongoDB.

Seed login:

```text
username: ada
password: password123
```

## How To Read The App As A Student

Start with a user action and follow it down the stack.

Example: create post

1. Frontend route `#compose` renders in `frontend/js/feed.js`.
2. Submit handler calls `api("/posts", ...)`.
3. nginx proxies `/api/posts` to FastAPI.
4. `backend/app/routers/posts.py` handles the request.
5. `current_user` dependency validates JWT and Redis session.
6. `MongoPostRepository.create_post()` writes the post document.
7. Redis TODO hooks are called for trending tags and cache invalidation.
8. `post_public()` combines Mongo post, PostgreSQL author, and Redis likes into one response.

That style of tracing applies to every feature.

