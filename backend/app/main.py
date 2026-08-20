from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.v1 import analytics, auth, events, experiments, items, recommendations, users
from app.core.config import get_settings
from app.core.limiter import limiter
from app.database.session import Base, engine

settings = get_settings()

# Auto-create tables on startup for local/dev convenience. In real
# deployments Alembic migrations (backend/alembic/) own schema changes.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Real-Time Recommendation Engine", version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(items.router)
app.include_router(events.router)
app.include_router(recommendations.router)
app.include_router(analytics.router)
app.include_router(experiments.router)


@app.get("/health")
def health():
    return {"status": "ok"}
