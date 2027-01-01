import hashlib
import json
import time
from contextlib import ExitStack
from pathlib import Path
from threading import Lock
from uuid import uuid4

import httpx

from app.api.schemas import SearchHit
from app.config import LLMSettings
from app.llm.grounding import SYSTEM, Citation, prompt, validate
from app.llm.plan import Plan
from app.llm.plan import payload as plan_payload
from app.llm.runtime import CHECKSUM, MODEL, local_server

CACHE = Path(__file__).resolve().parents[3] / ".cache" / "explanations"


class LocalLLM:
    """One lazy loopback server per application. Cache validated JSON only."""

    def __init__(self, settings: LLMSettings, cache: Path = CACHE) -> None:
        if not settings.llm_api_key or not settings.llm_api_key.get_secret_value().strip():
            raise ValueError("Set LLM_API_KEY in the root .env for local explanations")
        if settings.llm_provider != "llama.cpp" or settings.llm_model != MODEL.name:
            raise ValueError("Expected the installed llama.cpp provider and Qwen model")
        self.settings = settings
        self.cache = cache
        self._stack = ExitStack()
        self._lock = Lock()
        self._http: httpx.Client | None = None

    def close(self) -> None:
        with self._lock:
            self._stack.close()
            self._http = None

    def _client(self) -> httpx.Client:
        with self._lock:
            if self._http is None:
                self._http = self._stack.enter_context(local_server(self.settings.llm_api_key))
            return self._http

    def _request(self, payload: dict) -> str:
        client = self._client()
        for attempt in range(3):
            try:
                response = client.post("/v1/chat/completions", json=payload, timeout=20)
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"]
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code not in (429, 500, 502, 503, 504) or attempt == 2:
                    raise
            except httpx.TransportError:
                if attempt == 2:
                    raise
            time.sleep(0.25 * 2**attempt)
        raise RuntimeError("Local model retries exhausted")

    def plan(self, previous: str, message: str) -> Plan:
        body = plan_payload(self.settings.llm_model, previous, message)
        return Plan.model_validate_json(self._request(body))

    def explain(self, query: str, hit: SearchHit) -> Citation:
        payload = {
            "model": self.settings.llm_model,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt(query, hit)},
            ],
            "temperature": 0,
            "max_tokens": 160,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "citation", "schema": Citation.model_json_schema()},
            },
        }
        digest = hashlib.sha256(
            (CHECKSUM + json.dumps(payload, sort_keys=True)).encode()
        ).hexdigest()
        path = self.cache / f"{digest}.json"
        if path.exists():
            try:
                return validate(path.read_text(encoding="utf-8"), hit)
            except (ValueError, OSError):
                pass
        result = validate(self._request(payload), hit)
        try:
            self.cache.mkdir(parents=True, exist_ok=True)
            temp = path.with_suffix(f".{uuid4().hex}.tmp")
            temp.write_text(result.model_dump_json(), encoding="utf-8")
            temp.replace(path)
        except OSError:
            pass  # An unwritable cache should not discard a verified answer.
        return result
