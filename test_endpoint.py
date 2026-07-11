def create_test_app():
    from fastapi import FastAPI

    app = FastAPI()

    @app.get("/task/{user_id}/formatted")
    async def formatted(user_id: str):
        return {"status": "working", "user_id": user_id}

    return app


def test_endpoint_app_factory_is_import_safe():
    assert callable(create_test_app)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(create_test_app(), port=8001)
