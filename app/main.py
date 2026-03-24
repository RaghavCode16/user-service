import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.auth import router as auth_router
from app.api.user import router as user_router
from app.api.health import router as health_router
from app.api.debug import router as debug_router

from app.core.logging import setup_logging
from app.core.exceptions import http_exception_handler, unhandled_exception_handler
from app.core.limiter import limiter
from app.core.middleware import RequestLoggingMiddleware

from app.db.session import engine
from app.db.base import Base

from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from app.core.config import TESTING

app = FastAPI()

instrumentator = Instrumentator().instrument(app)
instrumentator.expose(app)

app.add_middleware(RequestLoggingMiddleware)

setup_logging()


app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)

if TESTING:
    limiter.enabled = False

@app.exception_handler(RateLimitExceeded)
def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Rate limit exceeded"}
    )

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(health_router)
if os.getenv("ENV") != "production":
    app.include_router(debug_router)

#exception handlers
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)