from fastapi import FastAPI, Request, HTTPException
import asyncio
import json

app = FastAPI()

@app.get("/hello")
async def hello_user():
    return {"message": "Hello USER!!!"}

@app.post("/echo")
async def echo(request: Request):
    try:
        data = await request.json()
        if not isinstance(data, dict):
            raise HTTPException(status_code=400,detail="Expected a JSON object")
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    return {
        "received": data,
        "message": "Request reached the user container"
    }

@app.get("/slow")
async def slow():
    await asyncio.sleep(10)
    return {"message": "Finally responded"}