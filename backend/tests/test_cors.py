import asyncio

from httpx import ASGITransport, AsyncClient

from app.main import app


def test_browser_access() -> None:
    async def run() -> None:
        origin = "http://127.0.0.1:5173"
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            allowed = await c.get("/health", headers={"Origin": origin})
            assert allowed.headers["access-control-allow-origin"] == origin
            assert "retry-after" in allowed.headers["access-control-expose-headers"].lower()
            blocked = await c.get("/health", headers={"Origin": "https://example.org"})
            assert "access-control-allow-origin" not in blocked.headers
            for path, method, status in [
                ("/search", "GET", 200),
                ("/search", "POST", 400),
                ("/chat", "POST", 200),
                ("/identify", "POST", 200),
                ("/discover", "POST", 200),
                ("/identify", "GET", 400),
                ("/chat", "GET", 400),
            ]:
                preflight = await c.options(
                    path,
                    headers={"Origin": origin, "Access-Control-Request-Method": method},
                )
                assert preflight.status_code == status

    asyncio.run(run())
