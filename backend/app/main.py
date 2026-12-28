from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.limit import ExplanationLimit
from app.api.search import router
from app.llm.service import ExplanationService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.explanation_limit = ExplanationLimit()
    app.state.explanations = ExplanationService()
    try:
        yield
    finally:
        app.state.explanations.close()


app = FastAPI(title="Sonar", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173"],
    allow_methods=["GET"],
    expose_headers=["Retry-After"],
)
app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
