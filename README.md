# Distributed Rate Limiter & API Gateway

A distributed rate-limiting API gateway built with **Python, FastAPI, Redis, Lua, and HTTPX**.

The gateway uses the Token Bucket algorithm to control incoming API traffic based on client IP addresses. It integrates Redis-backed distributed state, atomic Lua operations, API key authentication, request validation, and reverse proxying to backend services.

The application is containerised using Docker Compose and includes automated tests and a GitHub Actions CI pipeline.

## Features

- **Distributed rate limiting** – Redis stores shared rate-limit state across gateway instances.
- **Token Bucket algorithm** – controls request rates using configurable bucket capacity and refill rates.
- **Atomic operations** – Lua scripts execute token checks, refills, and updates atomically within Redis.
- **Automatic expiration** – inactive rate-limit buckets expire through Redis TTL.
- **API key authentication** – validates incoming requests using an API key.
- **Reverse proxy** – forwards requests to backend services using HTTPX.
- **Header filtering** – removes hop-by-hop headers and prevents API keys from being forwarded to backend services.
- **Request size limits** – enforces request body and header size limits.
- **Error handling** – handles backend connection failures, timeouts, Redis failures, and invalid requests.
- **Containerisation** – gateway, backend services, and Redis run using Docker Compose.
- **Automated testing** – pytest tests cover rate limiting, Redis operations, authentication, and gateway functionality.
- **Continuous integration** – GitHub Actions automatically runs the test suite on pushes and pull requests.
- **Performance benchmarking** – measures throughput and latency under concurrent workloads.

## Architecture

The application acts as an entry point between clients and backend services.

```mermaid
flowchart TD
    A[Client] --> B[API Gateway]
    B --> C[Request Size Validation]
    C --> D[Rate Limiting Middleware]
    D --> E[Redis + Lua]
    E --> F{Request Allowed?}
    F -->|No| G[HTTP 429]
    F -->|Yes| H[API Key Authentication]
    H --> I{Valid API Key?}
    I -->|No| J[HTTP 401]
    I -->|Yes| K[Reverse Proxy]
    K --> L{Target Service}
    L -->|/user| M[Users Service]
    L -->|/products| N[Products Service]
    M --> O[Backend Response]
    N --> O
    O --> B
    B --> A
```

### Components

| Component | Responsibility |
|---|---|
| `main.py` | Gateway application, middleware, authentication, and lifecycle management |
| `proxy.py` | Routes requests to backend services and handles proxy communication |
| `limiter.py` | Token Bucket algorithm implementation |
| `rateLimiter.py` | Rate limiter abstraction |
| `storage.py` | Original in-memory storage backend |
| `redis_storage.py` | Redis-backed rate-limit storage |
| `redis_client.py` | Redis connection configuration |
| `users.py` | Users backend service |
| `products.py` | Products backend service |
| `middleware/request_size_limit.py` | Request body and header size validation |
| `scripts/token_bucket.lua` | Atomic token bucket operations |

## How It Works

### 1. Rate Limiting

The gateway applies the Token Bucket algorithm to incoming requests.

Each client IP address is assigned a bucket containing a limited number of tokens.

- Every incoming request consumes one token.
- Tokens are replenished over time at a configured refill rate.
- Requests are accepted when at least one token is available.
- Requests are rejected when the bucket has insufficient tokens.

### Configuration

The current implementation uses:

| Parameter | Value |
|---|---:|
| Bucket capacity | 2 tokens |
| Initial tokens | 2 |
| Refill rate | 10 tokens/minute |
| Redis TTL | 1,800 seconds |

### 2. Redis and Lua Atomicity

Rate-limit state is stored in Redis hashes, with a separate key for each client IP address.

A Lua script performs the following operations:

1. Retrieves the current Redis server time.
2. Checks whether the client's bucket exists.
3. Creates a new bucket when necessary.
4. Calculates elapsed time and replenishes tokens.
5. Determines whether the request can be accepted.
6. Updates the token count and timestamp.
7. Refreshes the bucket's expiration time.

Executing these operations inside a single Lua script ensures that token checks and updates happen atomically. Concurrent requests cannot interleave their token operations and consume the same token.

### 3. API Gateway and Reverse Proxy

The gateway routes requests based on their URL prefix.

| Incoming path | Backend service |
|---|---|
| `/user/*` | Users service |
| `/products/*` | Products service |

The gateway uses a shared HTTPX asynchronous client to forward requests.

It forwards the HTTP method, query parameters, request body, and permitted headers, then returns the backend response to the client.

Hop-by-hop headers and the incoming API key are excluded from forwarded requests.

### 4. Authentication and Request Validation

The gateway requires an API key supplied through the `X-API-Key` request header.

Additional protections include:

- Request body size limit of 1 MiB.
- Application-level aggregate request header size limit of 16 KiB.
- Invalid API keys return HTTP 401.
- Requests exceeding the body size limit return HTTP 413.
- Oversized headers return HTTP 431.
- Backend connection failures return HTTP 502.
- Backend timeouts return HTTP 504.
- Redis failures return HTTP 503.

The gateway uses a fail-closed approach when Redis is unavailable, preventing requests from bypassing rate limiting.

## Technology Stack

- **Python** – application logic.
- **FastAPI** – gateway and backend HTTP services.
- **HTTPX** – asynchronous HTTP proxying.
- **Redis** – distributed rate-limit state.
- **Lua** – atomic Redis operations.
- **Docker** – application containerisation.
- **Docker Compose** – multi-container orchestration.
- **pytest** – automated testing.
- **GitHub Actions** – continuous integration.
- **ThreadPoolExecutor** – concurrent benchmark workloads.

## Getting Started

### Prerequisites

- Docker and Docker Compose.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/Fabi2708/distributed-rate-limiter.git
cd distributed-rate-limiter
```

### 2. Configure environment variables

Create a local environment file:

```bash
cp .env.example .env
```

Configure your environment variables:

```env
API_KEY=your-secret-api-key
REDIS_HOST=redis
REDIS_PORT=6379
```

Use a securely generated API key rather than the example placeholder.

### 3. Start the application

Build and start the containers:

```bash
docker compose up --build -d
```

Docker Compose starts the gateway, Users service, Products service, and Redis.

The gateway is available at:

```text
http://localhost:8000
```

### 4. Test the API

Send an authenticated request to the Users service through the gateway:

```bash
curl http://localhost:8000/user/hello \
  -H "X-API-Key: your-secret-api-key"
```

Example response:

```json
{
  "message": "Hello USER!!!"
}
```

You can also access the Products service:

```bash
curl http://localhost:8000/products/list \
  -H "X-API-Key: your-secret-api-key"
```

Example response:

```json
[
  "apple",
  "banana",
  "cherry"
]
```

The first two requests from a new client IP are accepted under the default bucket configuration. Subsequent requests are rejected until tokens are replenished.

Example rate-limit response:

**HTTP 429**

```json
{
  "detail": "Too many requests!"
}
```

### 5. Stop the application

```bash
docker compose down
```

Redis uses a named Docker volume for data persistence. To remove the containers and persistent Redis volume:

```bash
docker compose down -v
```

**Warning:** The `-v` option deletes the stored Redis volume and its data.

## Testing

Automated tests are implemented using pytest.

Run the complete test suite inside the gateway container:

```bash
docker compose exec gateway python -m pytest -v
```

The tests cover:

- API request handling.
- Gateway authentication.
- Backend request forwarding.
- Token bucket behaviour.
- Redis-backed storage.
- Token replenishment.
- Concurrent requests.
- Redis TTL expiration.

The test fixture uses `FLUSHDB` to reset Redis state. Tests must therefore run against a dedicated test Redis database or instance.

### Continuous Integration

GitHub Actions automatically executes the test suite on pushes and pull requests.

The workflow provisions Redis, starts the Users and Products backend services, configures the test environment, and executes pytest.

Workflow configuration:

```text
.github/workflows/tests.yml
```

## Performance Benchmarking

The original rate limiter was evaluated using concurrent workloads against Redis.

### Methodology

The benchmark uses:

- 100 unique client IP addresses.
- 10 requests per IP address.
- 1,000 total requests per run.
- Bucket capacity of 2 tokens per client.
- Four repetitions for each worker configuration.

The expected result is 200 accepted requests and 800 rejected requests, assuming negligible token replenishment during the workload.

The benchmark measures:

- **Throughput:** completed requests per second.
- **Average service time:** time spent inside the Redis-backed rate-limiting operation.
- **Average latency:** time from task submission to completion.
- **P95 and P99 latency:** latency experienced by the slower requests.

### Rate Limiter Results

Average results across four runs:

| Worker Threads | Throughput (req/s) | Average Latency (ms) |
|---:|---:|---:|
| 1 | 7,580 | 66.015 |
| 2 | 12,047 | 43.563 |
| 5 | 7,299 | 65.780 |
| 10 | 7,103 | 64.581 |

The highest measured throughput occurred with two worker threads, reaching approximately **12,047 requests per second**.

Increasing concurrency beyond two workers did not improve throughput in this test environment.

### Redis PING Comparison

A separate benchmark measured Redis PING operations using the same Python Redis client and thread-pool approach.

| Worker Threads | PING Throughput (req/s) |
|---:|---:|
| 1 | 8,489 |
| 2 | 14,326 |
| 5 | 7,175 |
| 10 | 7,135 |

The PING benchmark exhibited a similar performance pattern to the rate limiter benchmark. This suggests that the observed degradation at higher concurrency is not exclusive to the Lua rate-limiting implementation.

Further investigation would be required to isolate the exact cause, which may involve Python thread scheduling, Redis connection handling, or the Docker/WSL networking environment.

**Benchmark limitations:** These measurements represent a local development environment, not production infrastructure. Results may vary with hardware, container configuration, network conditions, and workload characteristics. They should not be interpreted as production capacity guarantees.

## Project Structure

```text
distributed-rate-limiter/
│
├── app/
│   ├── middleware/
│   │   └── request_size_limit.py
│   ├── scripts/
│   │   └── token_bucket.lua
│   ├── __init__.py
│   ├── limiter.py
│   ├── main.py
│   ├── proxy.py
│   ├── products.py
│   ├── rateLimiter.py
│   ├── redis_client.py
│   ├── redis_storage.py
│   ├── storage.py
│   └── users.py
│
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_limiter.py
│   ├── test_main.py
│   ├── test_rate.py
│   ├── test_redis_client.py
│   ├── test_redis_storage.py
│   ├── test_storage.py
│   └── test_ttl.py
│
├── scripts/
│   ├── load_test.py
│   └── ping_benchmark.py
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── README.md
└── requirements.txt
```

## Future Improvements

- Configurable rate-limiting policies per route or client.
- Additional rate-limiting algorithms.
- Monitoring and metrics collection.
- Improved benchmark isolation and repeatability.
- Distributed deployment and load testing across multiple gateway instances.
- More comprehensive integration and failure-recovery testing.
