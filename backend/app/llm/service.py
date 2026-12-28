from concurrent.futures import ThreadPoolExecutor
from threading import Lock

from app.api.schemas import ExplainedHit, SearchHit
from app.config import LLMSettings
from app.llm.client import LocalLLM
from app.llm.grounding import fallback
from app.llm.runtime import WORKERS


class ExplanationService:
    def __init__(self) -> None:
        self._lock = Lock()
        self._model: LocalLLM | None = None
        self._pool = ThreadPoolExecutor(max_workers=WORKERS)

    def model(self) -> LocalLLM:
        with self._lock:
            if self._model is None:
                self._model = LocalLLM(LLMSettings())
            return self._model

    def explain(self, query: str, hits: list[SearchHit]) -> list[ExplainedHit]:
        def one(hit: SearchHit) -> ExplainedHit:
            try:
                citation = self.model().explain(query, hit)
            except Exception:
                # A provider failure must never discard the ranking or expose its raw error.
                return ExplainedHit(
                    **hit.model_dump(),
                    **fallback(hit).model_dump(),
                    explanation_source="fallback",
                )
            return ExplainedHit(
                **hit.model_dump(), **citation.model_dump(), explanation_source="model"
            )

        # map preserves retrieval order while bounding concurrent CPU inference.
        return list(self._pool.map(one, hits))

    def close(self) -> None:
        self._pool.shutdown(wait=True)
        if self._model is not None:
            self._model.close()
