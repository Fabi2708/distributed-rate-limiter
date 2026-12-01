from fastapi import FastAPI, Request
import asyncio

app = FastAPI()

@app.get("/hello")
async def hello_user():
    return {"message": "Hello USER!!!"}

@app.post("/echo")
async def echo(request: Request):
    data = await request.json()
    return {
        "received": data,
        "message": "Request reached the user container"
    }

@app.get("/slow")
async def slow():
    await asyncio.sleep(10)
    return {"message": "Finally responded"}