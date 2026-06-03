# debug_main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("🔧 Registering formatted endpoint...")

@app.get("/task/{user_id}/formatted")
async def formatted_endpoint(user_id: str):
    print(f"✅ Formatted endpoint HIT for: {user_id}")
    return {
        "housing": [{"name": "Test PG", "distance": 2.5, "price": 10000}],
        "internships": [{"title": "Test Intern", "company": "Test Corp"}],
        "budget": {"rent": 8000}
    }

@app.get("/health")
async def health():
    return {"status": "ok"}

print("🔧 Starting server...")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)