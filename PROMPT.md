Build a small but complete multi-database social network application that demonstrates polyglot persistence. This is for a university Database Systems course, so the architecture must be pedagogically clear: each database is chosen for its specific strength, and the code must make that reasoning obvious through comments and structure.

## Tech Stack
- Backend: Python with FastAPI, using async where appropriate. Pydantic models for all request/response schemas.
- Frontend: Plain HTML, CSS, and vanilla JavaScript only — NO frameworks, NO build step, NO npm. Use the native fetch() API for backend calls. Organize as static files (index.html, styles.css, and a small set of .js modules, e.g. api.js, auth.js, feed.js). Served by a lightweight static server (nginx) inside its own container. The UI must look modern and polished (see Frontend Design section) — vanilla does NOT mean ugly.
- Everything must be fully dockerized (see Dockerization section below).

## Databases and Their Roles (polyglot persistence — this division is the point)
1. PostgreSQL — relational source of truth. Stores users, authentication credentials, and the follow/follower relationships as a join table. Enforces referential integrity and uniqueness constraints. Use SQLAlchemy (async) + Alembic migrations.
2. MongoDB — document store for posts and comments. Posts have flexible, nested structure (text, optional media metadata, tags, embedded comment threads). Use Motor (async Mongo driver).
3. Redis — caching and ephemeral state. Powers: (a) a cache of each user's home feed, (b) per-post like counters, (c) a "trending tags" sorted set, and (d) simple session/token storage. Use redis-py async.
4. Neo4j — social graph for recommendations. Mirrors the follow relationships and powers "people you may know" (friends-of-friends) and "suggested posts from your network." Use the official neo4j async driver.

## Core Functionality (you implement this fully — it must work end to end)
- User registration and login (JWT-based; store/validate sessions in Redis).
- Create / read / delete posts (Mongo), with tags.
- Follow / unfollow users (write to Postgres as source of truth, and mirror the edge into Neo4j).
- Home feed: posts from people the user follows, newest first.
- Like a post (Redis counter), display like counts.
- Frontend pages (plain HTML/CSS/JS): login/register, a feed view, a profile view, a "create post" form, and a "suggestions" panel. Keep the UI minimal but functional and readable.

## Frontend Design (make it genuinely modern and polished — no generic Bootstrap look)
The goal is a UI that feels like a contemporary social app, built with pure HTML/CSS/JS.

- Design system: define CSS custom properties (variables) for a cohesive palette, spacing scale, border-radius, and shadows in :root. Support both light and dark mode via a toggle (prefers-color-scheme as default, with a manual override stored in localStorage).
- Aesthetic: clean, spacious, card-based feed. Generous whitespace, a clear typographic hierarchy, and one tasteful accent color. Use a modern variable font from the system stack or a single self-hosted font (no external CDN at runtime, since everything is dockerized/offline).
- Layout: responsive, mobile-first, using CSS Grid and Flexbox. A sticky top nav, a centered feed column, and a right-hand sidebar for the suggestions panel that collapses on mobile.
- Components to style nicely: post cards (avatar, username, timestamp, content, tag chips, like button with animated count), the compose box, profile header, follow/unfollow buttons with clear states, and the suggestions panel.
- Micro-interactions: subtle CSS transitions on hover/press, an animated like button (e.g. a heart that pops/scales), skeleton loading placeholders while fetch() is in flight, and toast notifications for actions (post created, followed, errors).
- Polish details: empty states with friendly messaging, loading and error states for every async action, focus-visible styles for accessibility, and proper semantic HTML.
- Keep it dependency-free: no Tailwind, no UI kits — hand-written modern CSS only. Avatars can be generated (e.g. initials on a colored circle, or a deterministic pattern from the username).
- Do not over-engineer the JS: keep it readable vanilla modules. The sophistication should live in the CSS.

## Student TODO Features (DO NOT IMPLEMENT — leave clearly marked stubs)
These are the exercises students will complete. For each, leave a clearly commented stub:
- the function/endpoint signature in place,
- a `# TODO(student): ...` comment describing the task,
- a docstring with acceptance criteria,
- and a failing or placeholder return so the app still starts.

Spread them across all four databases for balance:

1. [PostgreSQL] Implement the "mutual follows / friends" query — return users who follow each other, using a single SQL join. Stub the endpoint and the repository method.
2. [MongoDB] Implement full-text search over post content and tags, returning paginated results sorted by recency. Stub the query; leave a note that a text index is required.
3. [Redis] Implement the "trending tags" feature: every time a post is created its tags increment a sorted set; expose an endpoint returning the top N tags over a rolling window. Stub the increment hook and the read endpoint.
4. [Neo4j] Implement "people you may know": friends-of-friends not already followed, ranked by number of shared connections. Stub the Cypher query and endpoint.
5. [Cross-DB / cache invalidation] Implement home-feed cache invalidation: when a followed user posts, the follower's cached feed in Redis must be invalidated or updated. Stub the invalidation logic at the post-creation path.

## Dockerization (everything runs in containers — this is a hard requirement)
- A single docker-compose.yml at the project root that brings up the ENTIRE stack with one command (`docker compose up`): postgres, mongodb, redis, neo4j, the FastAPI backend, and the nginx-served frontend.
- The backend has its own Dockerfile (Python base image, installs dependencies, runs uvicorn).
- The frontend has its own Dockerfile (nginx base image serving the static HTML/CSS/JS; include an nginx.conf that serves the files and proxies /api to the backend so there are no CORS headaches).
- Use named volumes to persist data for each of the four databases.
- Use docker-compose healthchecks for every database, and make the backend `depends_on` the databases with `condition: service_healthy` so startup ordering is correct.
- All configuration (DB hosts, ports, credentials, JWT secret) via environment variables, with a committed .env.example documenting every variable. Inside the compose network, services reference each other by service name (e.g. host `postgres`, `mongodb`, `redis`, `neo4j`), NOT localhost.
- Database initialization/migrations (Alembic for Postgres, any required Mongo indexes, Neo4j constraints) must run automatically on startup or via a documented one-line command.
- The seed script must be runnable inside the backend container (e.g. `docker compose exec backend python -m app.seed`) and documented in the README.
- A .dockerignore to keep images lean.

## Deliverable Requirements
- A README with: architecture diagram (text/ASCII is fine), an explicit table mapping each database to its responsibility and *why* it was chosen, setup instructions (the single docker-compose command), how to seed data, how to access each service (frontend URL, backend docs URL, Neo4j browser, etc.), and a "Student Tasks" section listing the 5 TODOs with their acceptance criteria.
- Seed script that populates realistic sample data across all four databases (e.g. ~10 users, follow relationships, ~30 posts with tags) so students can test immediately.
- Clear separation of concerns: routers / services / repositories, with one repository module per database so students can see exactly where each DB is touched.
- Inline comments at each DB boundary explaining what is being stored and why it lives in that database.
- All five student TODOs must be findable with a single grep for `TODO(student)`.

Make the code clean, runnable, and well-organized. The entire app must start from a clean checkout with one `docker compose up`. Prioritize clarity and correctness of the polyglot architecture over feature breadth. The frontend must be genuinely modern and polished while remaining pure vanilla HTML/CSS/JS.