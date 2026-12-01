from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import JSONResponse
from app.rateLimiter import RateLimiter
from app.storage import Storage
from app.redis_storage import RedisStorage
from app.proxy import proxy_request
from contextlib import asynccontextmanager
import httpx
import os
import secrets

@asynccontextmanager
async def lifespan(app: FastAPI):
    if not API_KEY:
        raise RuntimeError("API_KEY environment variable is not set")
    app.state.client = httpx.AsyncClient()
    
    yield

    await app.state.client.aclose()

storage = RedisStorage()
rate_limiter = RateLimiter(storage)
API_KEY = os.getenv("API_KEY")
app = FastAPI(lifespan=lifespan)

async def authenticate(request: Request):
    supplied_key = request.headers.get("X-API-Key")
    if not supplied_key or not secrets.compare_digest(supplied_key,API_KEY):
        raise HTTPException(status_code=401,detail="Invalid Api Key")

@app.middleware("http")
async def rate_limit(request: Request, call_next):
    client_host = request.client.host
    if not rate_limiter.allow_request(client_host):
        return JSONResponse(status_code=429, content={"detail": "Too many requests!"})
    return await call_next(request)

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def gateway(request: Request, _: None = Depends(authenticate)):
    return await proxy_request(request, request.app.state.client)
