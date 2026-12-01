from fastapi import FastAPI

app = FastAPI()

@app.get("/list")
async def get_products():
    return ["apple", "banana", "cherry"]