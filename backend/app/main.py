from fastapi import FastAPI

app = FastAPI(title="Sonar")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
