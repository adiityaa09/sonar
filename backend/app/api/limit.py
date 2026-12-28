from collections import deque
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request


class ExplanationLimit:
    """Sliding one-minute window per peer address, local to a single API worker."""

    def __init__(self, limit: int = 5) -> None:
        self.limit = limit
        self._requests: dict[str, deque[float]] = {}
        self._lock = Lock()

    def check(self, peer: str) -> None:
        with self._lock:
            now = monotonic()
            expired = [key for key, queue in self._requests.items() if queue[-1] <= now - 60]
            for key in expired:
                del self._requests[key]
            window = self._requests.setdefault(peer, deque())
            while window and window[0] <= now - 60:
                window.popleft()
            if len(window) >= self.limit:
                retry = max(1, ceil(window[0] + 60 - now))
                raise HTTPException(
                    429,
                    "Explanation request limit reached",
                    headers={"Retry-After": str(retry)},
                )
            window.append(now)


def check_limit(request: Request) -> None:
    request.app.state.explanation_limit.check(
        request.client.host if request.client else "local"
    )
