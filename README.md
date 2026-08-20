# Real-Time Recommendation Engine

A full-stack recommendation platform that recommends courses to users based on their
behavior, combining **popularity**, **content-based (TF-IDF)**, and **collaborative
filtering** signals into a single hybrid ranker. Supports offline evaluation, online
A/B testing, and real-time updates driven by a Redis Streams event pipeline.

## What the system does

A user browses a catalog of ~1,000 items. Every view/click/like/save/purchase is
recorded as an event. Those events feed three recommendation signals — what's
generally popular, what's textually similar to things you've engaged with, and
what people with similar behavior also engaged with — which are blended into a
ranked, cached list with an honest, signal-derived explanation for each pick.

## Architecture

```mermaid
flowchart TD
    User[User] --> FE[Next.js Frontend]
    FE --> API[FastAPI]
    API --> RecAPI[Recommendation API]
    API --> EventAPI[Event API]
    API --> UserAPI[User API]
    EventAPI --> Stream[Redis Streams]
    Stream --> Worker[Event Worker]
    Worker --> DB[(PostgreSQL)]
    Worker --> Cache[(Redis Cache)]
    DB --> Engine[Recommendation Engine]
    Engine --> Pop[Popularity]
    Engine --> CB[Content-Based / TF-IDF]
    Engine --> CF[Collaborative Filtering]
    Pop --> Hybrid[Hybrid Ranking]
    CB --> Hybrid
    CF --> Hybrid
    Hybrid --> Cache
    Cache --> RecAPI
    RecAPI --> FE
```

**Real-time update loop** (spec section 7): a `POST /events` writes the event to
Postgres synchronously (cheap), then publishes it to a Redis Stream. A separate
worker process (`app/workers/event_worker.py`) consumes the stream, updates the
user's preference profile, and invalidates `recommendations:user:{id}` in the
cache — so the *next* `GET /recommendations` call recomputes fresh, personalized
results instead of serving something stale.

## Recommendation algorithms

| Signal | Approach | Why |
|---|---|---|
| Popularity | Normalized interaction/popularity score, optional category filter | Cheap, always available — the cold-start fallback |
| Content-based | TF-IDF over title+description+tags, cosine similarity to a weighted user text profile | No GPU/embedding service needed for v1; fast, explainable, easy to recompute per request at this catalog size |
| Collaborative | Item-item cosine similarity over an implicit-feedback user-item matrix | Simple to reason about ("people who engaged with X also engaged with Y"), supports both item-similarity and user-similarity queries from the same sparse matrix |
| Hybrid | `score = w_pop*pop + w_collab*collab + w_content*content`, weights configurable via env vars | Lets you tune the balance without redeploying code; used directly by `/api/v1/recommendations` |

Recommendation **reasons are never fabricated** — they're derived from which
signal actually drove the score (e.g. *"Recommended because you interacted with 7
Product Management item(s), and other users with similar activity engaged with
this."*). A user with no history gets an honest *"Trending now in X"* instead of
an invented personalization story (cold start, spec section 9).

## Database design

`users`, `items`, `user_events`, `user_preferences`, `recommendations`,
`experiments`, `experiment_assignments` — SQLAlchemy models in `backend/app/models/`,
migrations managed by Alembic (`backend/alembic/`). Indexes on the columns that
matter for the hot paths: `user_events(user_id, created_at)` for profile lookups,
`user_events(item_id, event_type)` for collaborative filtering, `items(category,
popularity)` for popularity/cold-start queries.

## API

```
/api/v1/auth          register, login (JWT)
/api/v1/users          me, preferences
/api/v1/items           browse/search catalog
/api/v1/events          POST view/click/like/save/purchase -> Redis Stream
/api/v1/recommendations GET hybrid recommendations, cached
/api/v1/analytics       platform summary: CTR, engagement rate, conversion rate
/api/v1/experiments     create, assign variant, track, results
```

Full interactive docs at `http://localhost:8000/docs` once running.

## ML evaluation

```
DATABASE_URL=sqlite:///./dev.db python -m evaluation.run --k 10
```

(`evaluation/run.py` is a thin top-level alias; the implementation lives in
`ml/evaluation/run.py` alongside the rest of the ML code — `python -m
ml.evaluation.run --k 10` works identically.)

Holds out each user's most recent like/save/purchase, regenerates recommendations
without it using the *exact same code path* that serves production traffic, and
reports Precision@K, Recall@K, MAP@K, and NDCG@K. Numbers are computed from
whatever's actually in the database — an empty DB honestly reports zeros rather
than fabricated metrics.

Example run against the 1,000-item / 200-user synthetic dataset in `data/`:

```
Evaluated 117 users (held-out most-recent like/save/purchase).
Precision@10: 0.0991
Recall@10:    0.9915
MAP@10:       0.4358
NDCG@10:      0.5688
```

## Performance benchmarks

```
DATABASE_URL=sqlite:///./dev.db python -m ml.benchmarking.benchmark
```

Measured (not invented) on this synthetic dataset in this sandbox — expect
different numbers on your machine and with Postgres/Redis instead of SQLite/
in-memory fallback:

```
Uncached recommendation generation (n=50)
  avg: 278.20 ms   p50: 272.12 ms   p95: 361.34 ms   p99: 390.51 ms

Cached recommendation lookup (n=50)
  avg: 0.29 ms     p50: 0.24 ms     p95: 0.55 ms     p99: 0.77 ms

Event ingestion throughput: 8631.7 events/sec (direct DB write, no HTTP layer)
```

## A/B testing

`POST /api/v1/experiments` creates an experiment; `POST /experiments/{id}/assign`
deterministically buckets a user into variant A or B (hash of experiment id +
user id, so the same user always lands in the same bucket); `POST
/experiments/{id}/track` records real click/conversion events;
`GET /experiments/{id}/results` aggregates true impression/click/conversion
counts per variant with CTR and conversion rate. Viewable in the frontend at
`/experiments`.

## Running locally

### With Docker (recommended)

```bash
cp .env.example .env   # edit JWT_SECRET_KEY for anything beyond local dev
docker compose up
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000 (docs at /docs)
- Postgres: localhost:5432, Redis: localhost:6379

### Without Docker

```bash
# Backend
cd backend
pip install -r requirements.txt
DATABASE_URL=sqlite:///./dev.db uvicorn app.main:app --reload

# Seed sample data (1,000 items, 200 synthetic users, ~2,400 events)
cd ..
python data/generate_items.py --count 1000
python data/generate_events.py --users 200
DATABASE_URL=sqlite:///./dev.db python scripts/seed_db.py

# Event worker (needs real Redis running)
cd backend
DATABASE_URL=sqlite:///../dev.db REDIS_URL=redis://localhost:6379/0 \
  python -m app.workers.event_worker
cd ..

# Frontend
cd frontend
npm install
npm run dev
```

### Tests

```bash
cd backend
pytest tests/ -v          # 21 tests: unit, integration, e2e
ruff check app tests      # lint
```

## Future improvements

- Swap item-item cosine similarity for ALS/matrix factorization once
  interaction volume justifies it (noted as the natural next step in
  `app/recommendation/collaborative.py`).
- Precompute and persist content/collaborative model artifacts on a schedule
  (`ml/training/train.py` already fits and pickles them) instead of rebuilding
  per-request once the catalog grows past what's cheap to recompute live.
- Replace TF-IDF with sentence embeddings for content-based scoring if item
  descriptions get longer/more nuanced than keyword overlap can capture.
- Add pagination and cursor-based item browsing for catalogs beyond a few
  thousand items.

## Interview questions this project is built to answer

**How does a user interaction become a recommendation?**
`POST /events` writes to Postgres and publishes to a Redis Stream. The event
worker consumes it, updates the user's preference profile, and invalidates their
cached recommendation set. The next `GET /recommendations` call rebuilds the
hybrid score for every candidate item and re-caches the result.

**How does the system handle a new user?**
No interaction history → `get_hybrid_recommendations` returns pure popularity
scores (optionally category-filtered), honestly labeled "Trending now" rather
than a fabricated personalization reason. As soon as the user's first event
lands, subsequent calls blend in content and collaborative signals.

**How would you scale this to 10 million users?**
Precompute and persist the content/collaborative models on a schedule instead
of rebuilding them per-request (the training script already produces
artifacts); shard or approximate the item-item similarity matrix (e.g.
approximate nearest neighbors) once it no longer fits comfortably in memory;
move from synchronous Redis Streams consumption to a partitioned consumer
group per worker instance; add read replicas for Postgres since recommendation
serving is read-heavy.

**How would you reduce recommendation latency?**
The cache already turns ~280ms uncached generation into <1ms cached lookups
(see benchmarks above) — the main lever beyond that is precomputing
candidate scores offline (nightly or streaming) rather than computing TF-IDF/
collaborative similarity synchronously on a cache miss.

**How would you evaluate whether the model is actually improving?**
The held-out evaluation in `ml/evaluation/run.py` (Precision/Recall/MAP/NDCG@K)
run against a snapshot before and after a change, plus the A/B testing
endpoints to measure real CTR/conversion lift in production rather than only
trusting offline metrics.

**How would you perform an A/B test?**
Create an experiment, hash-assign users to variant A/B deterministically so
assignment is stable across sessions, serve different algorithm configurations
per variant (e.g. different hybrid weights), and compare CTR/conversion via
`/experiments/{id}/results`.

**How would you handle Redis/Postgres failure?**
The cache layer (`app/services/cache.py`) already falls back to an in-memory
dict if Redis is unreachable so recommendation serving degrades gracefully
rather than hard-failing. `publish_event` swallows Redis publish failures so
event *ingestion* to Postgres (the source of truth) still succeeds even if the
stream is briefly down — the worker can catch up once Redis recovers. A
Postgres outage is the harder failure: the mitigation is read replicas plus
retry/backoff on the API layer, since recommendation serving depends on it
directly today.

**How would you prevent stale recommendations?**
Cache invalidation is tied to real events (any qualifying interaction
invalidates that user's cached set), not just a TTL — though a TTL
(`RECOMMENDATION_CACHE_TTL_SECONDS`) is also set as a safety net in case an
invalidation is ever missed.
