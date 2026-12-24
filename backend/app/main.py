from fastapi import FastAPI

from app.api.search import router

app = FastAPI(title="Sonar")
app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
