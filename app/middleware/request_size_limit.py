from starlette.types import ASGIApp, Scope, Receive, Send
from starlette.responses import JSONResponse

class RequestSizeLimitMiddleware:
    def __init__(self, app: ASGIApp, max_size: int, max_header_size: int):
        self.app = app
        self.max_size = max_size
        self.max_header_size = max_header_size

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        header_size = sum(
            len(name) + len(value) + 4
            for name, value in scope["headers"]
        )

        if header_size > self.max_header_size:
            response = JSONResponse(
                status_code=431,
                content={"detail": "Request headers too large"}
            )
            await response(scope, receive, send)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return

            body.extend(message.get("body", b""))
            if len(body) > self.max_size:
                response = JSONResponse(
                    status_code=413,
                    content={"detail": "Request body too large"}
                )
                await response(scope, receive, send)
                return

            if not message.get("more_body", False):
                break

        body_sent = False

        async def replay_receive():
            nonlocal body_sent

            if body_sent:
                return {"type": "http.disconnect"}

            body_sent = True

            return {
                "type": "http.request",
                "body": bytes(body),
                "more_body": False
            }

        await self.app(scope, replay_receive, send)