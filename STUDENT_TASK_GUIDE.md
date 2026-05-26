# Student Task Guide

This guide explains exactly what students need to implement, where to implement it, and how to check their work.

All required exercise markers can be found with:

```bash
grep -R "TODO(student)" -n backend
```

The app is intentionally runnable before these tasks are complete. The TODO endpoints currently return empty placeholder data or no-op behavior.

## Before Starting

Start the stack:

```bash
docker compose up --build
```

Seed sample data:

```bash
docker compose exec backend python -m app.seed
```

Use a seeded account:

```text
username: ada
password: password123
```

Useful URLs:

- Frontend: http://localhost:8088
- API docs: http://localhost:8000/docs
- Neo4j Browser: http://localhost:7474

## Task 1: PostgreSQL Mutual Follows

### Goal

Return users who have a mutual follow relationship with the authenticated user.

For user A, a mutual follow is user B where:

```text
A follows B
AND
B follows A
```

### Why PostgreSQL

The `follows` table is relational data:

- each follow references two users,
- duplicate edges are prevented by a unique constraint,
- mutual follows can be expressed as a self-join.

### Files To Edit

- `backend/app/repositories/postgres_repo.py`
- `backend/app/routers/users.py`

### Existing Stub

Repository method:

```python
async def mutual_follows(self, user_id: int) -> list[User]:
```

Endpoint:

```python
@router.get("/me/mutuals", response_model=list[UserPublic])
async def mutual_follows(...)
```

### What To Implement

In `backend/app/repositories/postgres_repo.py`, replace:

```python
# TODO(student): Implement mutual follows with a single SQL join in PostgreSQL.
return []
```

with a SQLAlchemy query that:

1. Looks at the `follows` table as `f1`.
2. Joins it to the same table as `f2`.
3. Finds rows where:
   - `f1.follower_id == user_id`
   - `f1.followed_id == f2.follower_id`
   - `f2.followed_id == user_id`
4. Joins the matched followed user id to the `users` table.
5. Returns `User` objects.

Recommended SQL shape:

```sql
SELECT users.*
FROM follows AS f1
JOIN follows AS f2
  ON f1.followed_id = f2.follower_id
JOIN users
  ON users.id = f1.followed_id
WHERE f1.follower_id = :user_id
  AND f2.followed_id = :user_id
ORDER BY users.username;
```

In SQLAlchemy, use `aliased(Follow)` for `f1` and `f2`.

### Router Work

`backend/app/routers/users.py` already calls:

```python
mutuals = await pg.mutual_follows(user.id)
```

Once the repository method works, the endpoint should return real data. You may leave the endpoint structure unchanged.

### How To Test Manually

1. Log in as `ada`.
2. Call:

```bash
TOKEN=$(curl -fsS -X POST http://localhost:8000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"ada","password":"password123"}' \
  | sed -E 's/.*"access_token":"([^"]+)".*/\1/')

curl -fsS http://localhost:8000/api/users/me/mutuals \
  -H "Authorization: Bearer $TOKEN"
```

Expected seeded mutuals include users where both directions exist, such as `grace`, `alan`, or `barbara` depending on seed relationships.

### Acceptance Criteria

- Uses one SQL self-join over `follows`.
- Does not load all follows and filter in Python.
- Returns `UserPublic` responses.
- Handles users with no mutual follows by returning `[]`.

## Task 2: MongoDB Full-Text Post Search

### Goal

Implement search over post text and tags using MongoDB full-text search.

### Why MongoDB

Posts are stored as flexible documents. MongoDB can index text fields inside those documents and search across them.

### Files To Edit

- `backend/app/core/mongo.py`
- `backend/app/repositories/mongo_repo.py`
- `backend/app/routers/posts.py`

### Existing Stubs

Index setup:

```python
# TODO(student): Add a text index covering post content and tags for the search exercise.
```

Repository method:

```python
async def search_posts(self, query: str, page: int, page_size: int) -> list[dict[str, Any]]:
```

Endpoint:

```python
@router.get("/search", response_model=SearchResponse)
async def search_posts(...)
```

### What To Implement

In `backend/app/core/mongo.py`, add a text index in `ensure_mongo_indexes()`:

```python
await mongo_db.posts.create_index([("text", "text"), ("tags", "text")])
```

In `backend/app/repositories/mongo_repo.py`, implement:

```python
async def search_posts(self, query: str, page: int, page_size: int) -> list[dict[str, Any]]:
```

Recommended behavior:

1. Calculate skip:

```python
skip = (page - 1) * page_size
```

2. Query using `$text`:

```python
{"$text": {"$search": query}}
```

3. Sort by recency:

```python
.sort("created_at", -1)
```

4. Apply `.skip(skip)` and `.limit(page_size)`.

5. Return documents with `to_list(length=page_size)`.

### Router Work

`backend/app/routers/posts.py` already calls:

```python
documents = await mongo.search_posts(q, page, page_size)
```

Once the repository method is complete, the endpoint should return serialized posts.

### How To Test Manually

```bash
TOKEN=$(curl -fsS -X POST http://localhost:8000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"ada","password":"password123"}' \
  | sed -E 's/.*"access_token":"([^"]+)".*/\1/')

curl -fsS "http://localhost:8000/api/posts/search?q=cache&page=1&page_size=5" \
  -H "Authorization: Bearer $TOKEN"
```

### Acceptance Criteria

- Uses MongoDB `$text`, not Python string filtering.
- Adds a text index on `text` and `tags`.
- Supports `page` and `page_size`.
- Sorts newest first by `created_at`.
- Returns the same post response shape as feeds.
- Empty search results return an empty `results` list, not an error.

## Task 3: Redis Trending Tags

### Goal

Track and return trending tags using Redis sorted sets.

When a post is created, its tags should increment counters. The API should return the top N tags.

### Why Redis

Redis sorted sets are a natural fit for ranked counters:

```text
member = tag
score = count
```

### Files To Edit

- `backend/app/repositories/redis_repo.py`
- `backend/app/routers/posts.py`

### Existing Stubs

Increment hook:

```python
async def increment_trending_tags(self, tags: list[str]) -> None:
```

Read endpoint support:

```python
async def top_trending_tags(self, limit: int) -> list[tuple[str, int]]:
```

Endpoint:

```python
@router.get("/trending-tags", response_model=list[TrendingTag])
async def trending_tags(...)
```

### What To Implement

Implement a rolling window. A simple recommended approach is hourly buckets.

Use keys like:

```text
trending:tags:YYYYMMDDHH
```

When a post is created:

1. Normalize each tag:
   - lowercase,
   - strip whitespace,
   - strip leading `#`,
   - ignore empty tags.
2. Increment the current hour sorted set:

```python
await self.client.zincrby(key, 1, tag)
```

3. Set an expiration on the bucket:

```python
await self.client.expire(key, 60 * 60 * 24)
```

For reading top tags:

1. Choose the last 24 hourly buckets.
2. Union them into a temporary key with `ZUNIONSTORE`.
3. Expire the temporary key quickly.
4. Read with:

```python
await self.client.zrevrange(temp_key, 0, limit - 1, withscores=True)
```

5. Convert scores to integers.
6. Return:

```python
[("redis", 12), ("postgres", 8)]
```

### Router Work

`backend/app/routers/posts.py` already calls:

```python
await redis.increment_trending_tags(post["tags"])
```

and:

```python
tags = await redis.top_trending_tags(limit)
```

Once Redis repository methods are implemented, the endpoint should work.

### How To Test Manually

Create a few posts:

```bash
TOKEN=$(curl -fsS -X POST http://localhost:8000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"ada","password":"password123"}' \
  | sed -E 's/.*"access_token":"([^"]+)".*/\1/')

curl -fsS -X POST http://localhost:8000/api/posts \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"text":"Redis sorted sets are useful","tags":["redis","systems"]}'

curl -fsS http://localhost:8000/api/posts/trending-tags
```

Expected response shape:

```json
[
  {"tag": "redis", "score": 1},
  {"tag": "systems", "score": 1}
]
```

### Acceptance Criteria

- Uses Redis sorted sets.
- Increments tags when posts are created.
- Normalizes tags consistently.
- Returns top N tags with scores.
- Uses a rolling time window instead of one permanent all-time key.
- Old window keys expire.

## Task 4: Neo4j People You May Know

### Goal

Recommend users based on friends-of-friends.

For user A, recommend user C when:

```text
A follows B
B follows C
A does not already follow C
C is not A
```

Rank C by how many shared intermediate users B connect A to C.

### Why Neo4j

This is a graph traversal. Cypher expresses it directly and readably.

### Files To Edit

- `backend/app/repositories/neo4j_repo.py`
- `backend/app/routers/suggestions.py`

### Existing Stub

Repository method:

```python
async def people_you_may_know(self, user_id: int, limit: int) -> list[dict]:
```

Endpoint:

```python
@router.get("/people", response_model=list[UserPublic])
async def people_you_may_know(...)
```

### What To Implement

In `backend/app/repositories/neo4j_repo.py`, replace:

```python
# TODO(student): Implement friends-of-friends recommendation Cypher query.
return []
```

with a Cypher query like:

```cypher
MATCH (me:User {id: $user_id})-[:FOLLOWS]->(shared:User)-[:FOLLOWS]->(candidate:User)
WHERE candidate.id <> $user_id
  AND NOT (me)-[:FOLLOWS]->(candidate)
RETURN candidate.id AS id, count(shared) AS shared_count
ORDER BY shared_count DESC, candidate.username ASC
LIMIT $limit
```

Return rows shaped like:

```python
{"id": 7, "shared_count": 2}
```

### Router Work

`backend/app/routers/suggestions.py` already does:

```python
rows = await graph.people_you_may_know(user.id, limit)
users = await pg.users_by_ids([row["id"] for row in rows])
```

However, preserve ranking. If `pg.users_by_ids()` already sorts by the input id order, returning ids in ranked order from Neo4j is enough.

### How To Test Manually

```bash
TOKEN=$(curl -fsS -X POST http://localhost:8000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"ada","password":"password123"}' \
  | sed -E 's/.*"access_token":"([^"]+)".*/\1/')

curl -fsS "http://localhost:8000/api/suggestions/people?limit=5" \
  -H "Authorization: Bearer $TOKEN"
```

### Acceptance Criteria

- Uses Neo4j Cypher, not PostgreSQL joins.
- Finds friends-of-friends.
- Excludes the current user.
- Excludes users already directly followed.
- Ranks by shared connection count.
- Respects the `limit` parameter.

## Task 5: Cross-DB Home Feed Cache Invalidation

### Goal

Keep Redis home feed caches fresh when a followed user creates a new post.

If user A follows user B, and user B creates a post, user A's cached feed should not continue showing stale data.

### Why This Is Cross-DB

This task connects three stores:

- PostgreSQL knows who follows whom.
- MongoDB stores the new post.
- Redis stores cached home feed post ids.

### Files To Edit

- `backend/app/repositories/redis_repo.py`
- `backend/app/routers/posts.py`
- Optional: `backend/app/repositories/postgres_repo.py` if you want to adjust follower lookup behavior.

### Existing Stub

Redis method:

```python
async def invalidate_home_feed_for_followers(self, author_id: int, follower_ids: list[int]) -> None:
```

Call site:

```python
follower_ids = await pg.followers_of(user.id)
await redis.invalidate_home_feed_for_followers(user.id, follower_ids)
```

### What To Implement

Recommended simple approach:

1. Build Redis keys:

```python
keys = [f"feed:{follower_id}" for follower_id in follower_ids]
```

2. Also invalidate the author's own feed because their home feed includes their own posts:

```python
keys.append(f"feed:{author_id}")
```

3. Delete only those keys:

```python
await self.client.delete(*keys)
```

4. Handle the no-key case safely:

```python
if keys:
    await self.client.delete(*keys)
```

### Alternative Approach

Instead of deleting feed caches, you may update each cached list by prepending the new post id. That requires changing the method signature to accept the new post id.

For this course app, deletion is simpler and acceptable because the next feed read will rebuild the cache from MongoDB.

### How To Test Manually

1. Log in as `ada`.
2. Load `/api/posts/feed` once to create a Redis cache.
3. Log in as a user Ada follows.
4. Create a post as that followed user.
5. Load Ada's feed again.
6. The new post should appear.

Example Redis inspection:

```bash
docker compose exec redis redis-cli KEYS 'feed:*'
```

After a followed user posts, the relevant follower cache key should disappear or be updated.

### Acceptance Criteria

- Invalidates only affected users' feed caches.
- Includes followers of the author.
- Includes the author's own feed cache.
- Does not clear all Redis keys.
- Does not clear unrelated users' feed caches.
- New posts appear after the next feed read.

## Suggested Implementation Order

1. PostgreSQL mutual follows
2. Neo4j people you may know
3. MongoDB full-text search
4. Redis trending tags
5. Cross-DB feed cache invalidation

This order starts with isolated read queries, then moves into write hooks and cache behavior.

## General Rules

- Keep each database operation inside its repository file.
- Do not put SQL, Mongo queries, Redis commands, or Cypher directly into frontend code.
- Do not make PostgreSQL responsible for posts.
- Do not make MongoDB responsible for auth.
- Do not make Redis the permanent source of truth.
- Do not make Neo4j the source of truth for follows; it is a mirror.

## Quick TODO Checklist

Use this list while working:

- `backend/app/repositories/postgres_repo.py`
  - Implement `mutual_follows()`.

- `backend/app/core/mongo.py`
  - Add MongoDB text index.

- `backend/app/repositories/mongo_repo.py`
  - Implement `search_posts()`.

- `backend/app/repositories/redis_repo.py`
  - Implement `increment_trending_tags()`.
  - Implement `top_trending_tags()`.
  - Implement `invalidate_home_feed_for_followers()`.

- `backend/app/repositories/neo4j_repo.py`
  - Implement `people_you_may_know()`.

- `backend/app/routers/users.py`
  - Confirm mutual follows endpoint returns real data.

- `backend/app/routers/posts.py`
  - Confirm search and trending endpoints return real data.

- `backend/app/routers/suggestions.py`
  - Confirm people suggestions return real data.

