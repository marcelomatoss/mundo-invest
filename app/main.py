from fastapi import FastAPI

from app.database import init_db
from app.routers import clientes, webhooks


def create_app() -> FastAPI:
    app = FastAPI(
        title="Mundo Invest - Client & Pipefy API",
        version="1.0.0",
        description="API de gestão de clientes com mapeamento para o Pipefy via GraphQL.",
    )

    @app.on_event("startup")
    def _startup() -> None:
        init_db()

    @app.get("/health", tags=["infra"])
    def health() -> dict:
        return {"status": "ok"}

    app.include_router(clientes.router)
    app.include_router(webhooks.router)
    return app


app = create_app()
