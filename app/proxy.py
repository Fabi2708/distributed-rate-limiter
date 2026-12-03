from fastapi import Request, Response, HTTPException
import httpx
import os

SERVICES = {
    "user": os.getenv("USERS_URL", "http://users:8001"),
    "products": os.getenv("PRODUCTS_URL", "http://products:8002")
}

HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}

async def proxy_request(request: Request, client: httpx.AsyncClient):
    path = request.url.path
    service = path.split("/")[1]
    path = path.removeprefix(f"/{service}")
    backend_url = SERVICES.get(service)
    
    if backend_url is None:
        raise HTTPException(status_code=404, detail="Service not found")
    
    target_url = f"{backend_url}{path}"
    connection_header = request.headers.get("connection", "")
    connection_headers = {
        header.strip().lower()
        for header in connection_header.split(",")
        if header.strip()
    }
    excluded_headers = HOP_BY_HOP_HEADERS | connection_headers
    proxy_req = client.build_request(
        method = request.method,
        url = target_url,
        headers={
            k: v
            for k, v in request.headers.items()
            if k.lower() not in excluded_headers and k.lower() != "host" and k.lower() != "x-api-key"
        },
        params=request.query_params,
        content=await request.body(),
    )
    try:
        proxy_resp = await client.send(proxy_req)
    except httpx.ConnectError:
        raise HTTPException(status_code=502,detail="Backend connection failed")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504,detail="Backend request timed out")
    except httpx.RequestError:
        raise HTTPException(status_code=502,detail="Backend request failed")

    connection_header = proxy_resp.headers.get("connection", "")
    connection_headers = {
        header.strip().lower()
        for header in connection_header.split(",")
        if header.strip()
    }
    excluded_headers = HOP_BY_HOP_HEADERS | connection_headers
    response_headers = {
        key: value
        for key, value in proxy_resp.headers.items()
        if key.lower() not in excluded_headers and key.lower() not in {"date", "server"}
    }
    return Response(
        content=proxy_resp.content,
        status_code=proxy_resp.status_code,
        headers=response_headers,
    )
