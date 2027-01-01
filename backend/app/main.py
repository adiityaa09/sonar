from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.chat import router as chat_router
from app.api.discover import router as discovery_router
from app.api.identify import router as identify_router
from app.api.limit import ExplanationLimit
from app.api.mainstream import router as mainstream_router
from app.api.search import router
from app.llm.service import ExplanationService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.chat_limit = ExplanationLimit(limit=12)
    app.state.explanation_limit = ExplanationLimit()
    app.state.explanations = ExplanationService()
    try:
        yield
    finally:
        app.state.explanations.close()


class LocalBrowserAccess:
    def __init__(self, app):
        def policy(method):
            return CORSMiddleware(
                app,
                allow_origins=["http://127.0.0.1:5173"],
                allow_methods=[method],
                expose_headers=["Retry-After"],
            )

        self.read = policy("GET")
        self.write = policy("POST")

    async def __call__(self, scope, receive, send):
        policy = (
            self.write
            if scope.get("path") in {"/chat", "/identify", "/discover"}
            else self.read
        )
        await policy(scope, receive, send)


app = FastAPI(title="Sonar", lifespan=lifespan)
app.add_middleware(LocalBrowserAccess)
app.include_router(router)
app.include_router(chat_router)
app.include_router(mainstream_router)
app.include_router(identify_router)
app.include_router(discovery_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
