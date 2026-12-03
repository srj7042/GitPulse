from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.db import Base, engine
from app.rate_limit import rate_limit_dependency
from app.routers import (
    activity,
    actions,
    analytics,
    auth,
    commits,
    dashboard,
    extension,
    issues,
    notifications,
    pull_requests,
    releases,
    repositories,
    search,
    sync,
    webhooks,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


settings = get_settings()

app = FastAPI(
    title="GitPulse API",
    description="Personal GitHub Command Center Backend",
    version="1.0.0",
    lifespan=lifespan,
    dependencies=[Depends(rate_limit_dependency)],
)

cors_origins = [settings.frontend_url]
if not settings.is_production:
    for dev_origin in ("http://127.0.0.1:5173", "http://localhost:5173"):
        if dev_origin not in cors_origins:
            cors_origins.append(dev_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none';"
    return response


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "gitpulse-api"}


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(commits.router)
app.include_router(pull_requests.router)
app.include_router(actions.router)
app.include_router(repositories.router)
app.include_router(issues.router)
app.include_router(releases.router)
app.include_router(analytics.router)
app.include_router(activity.router)
app.include_router(search.router)
app.include_router(notifications.router)
app.include_router(sync.router)
app.include_router(webhooks.router)
app.include_router(extension.router)
