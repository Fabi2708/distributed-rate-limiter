from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from app.rateLimiter import RateLimiter
from app.storage import Storage
from app.redis_storage import RedisStorage
from app.proxy import proxy_request
from contextlib import asynccontextmanager
import httpx

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.client = httpx.AsyncClient()

    yield

    await app.state.client.aclose()

storage = RedisStorage()
rate_limiter = RateLimiter(storage)
app = FastAPI(lifespan=lifespan)

@app.middleware("http")
async def rate_limit(request: Request, call_next):
    client_host = request.client.host
    if not rate_limiter.allow_request(client_host):
        return JSONResponse(status_code=429, content={"detail": "Too many requests!"})
    return await call_next(request)

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def gateway(request: Request):
    return await proxy_request(request, request.app.state.client)
