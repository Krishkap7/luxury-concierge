from fastapi import FastAPI

from .members import router as members_router
from .requests import router as requests_router
from .reviews import router as reviews_router
from .webhooks import router as webhooks_router


def create_app() -> FastAPI:
    app = FastAPI(title="luxury-concierge", version="0.1.0")

    @app.get("/health")
    def health():
        return {"ok": True}

    app.include_router(members_router)
    app.include_router(requests_router)
    app.include_router(reviews_router)
    app.include_router(webhooks_router)
    return app


app = create_app()
