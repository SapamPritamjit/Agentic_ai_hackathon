# test_endpoint.py
from fastapi import FastAPI
import uvicorn

app = FastAPI()

@app.get("/task/{user_id}/formatted")
async def formatted(user_id: str):
    return {"status": "working", "user_id": user_id}

if __name__ == "__main__":
    uvicorn.run(app, port=8001)