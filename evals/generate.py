import hashlib
import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from evals.local import CHECKSUM, WORKERS, complete, local_server
from evals.queries import ROOT, SYNTHETIC, Query, read_queries
from evals.sampling import Source, acceptable, prompt, sample_sources, words

CACHE = ROOT / "cache"
Generator = Callable[[str, int, set[str]], str]


def held_out_sample() -> list[Source]:
    from sqlalchemy import text

    from app.db import engine

    with engine.connect() as db:
        rows = db.execute(
            text("""
            SELECT source_id,genre,tags FROM tracks WHERE split='test'
            AND genre <> 'unknown' AND cardinality(tags)>0
        """)
        )
        return sample_sources([Source(i, g, tuple(t)) for i, g, t in rows])


def candidate(source: Source, generate: Generator, cache: Path, attempt: int) -> str:
    instruction = prompt(source)
    seed = source.source_id * 100 + attempt
    key = hashlib.sha256(f"{CHECKSUM}/b13735/v2/{seed}/{instruction}".encode()).hexdigest()
    path = cache / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    answer = generate(instruction, seed, words(" ".join((source.genre, *source.tags))))
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(answer), encoding="utf-8")
    tmp.replace(path)
    return answer


def build(sources: list[Source], generate: Generator, cache: Path) -> list[Query]:
    cache.mkdir(parents=True, exist_ok=True)
    accepted: dict[int, Query] = {}
    used: set[str] = set()
    # Process futures in stable source order so duplicate resolution is reproducible.
    with ThreadPoolExecutor(WORKERS) as pool:
        for attempt in range(30):
            pending = [s for s in sources if s.source_id not in accepted]
            if not pending:
                break
            jobs = [pool.submit(candidate, s, generate, cache, attempt) for s in pending]
            for source, job in zip(pending, jobs, strict=True):
                answer = job.result()
                if acceptable(answer, source) and answer.casefold() not in used:
                    accepted[source.source_id] = Query(
                        query=answer, relevant_source_ids=[source.source_id]
                    )
                    used.add(answer.casefold())
                if len(accepted) % 25 == 0 and len(accepted) > 0:
                    print(f"Accepted {len(accepted)}/{len(sources)}", flush=True)
            print(f"Pass {attempt + 1}: {len(accepted)} accepted", flush=True)
    if len(accepted) != len(sources):
        raise ValueError("Query validation incomplete. Cached responses retained.")
    return [accepted[s.source_id] for s in sources]


def validate(rows: list[Query], sources: list[Source]) -> None:
    for row, source in zip(rows, sources, strict=True):
        if row.relevant_source_ids != [source.source_id] or not acceptable(row.query, source):
            raise ValueError("Synthetic query or label failed verification")


def main() -> None:
    sources = held_out_sample()
    if SYNTHETIC.exists():
        validate(read_queries(SYNTHETIC), sources)
        print("Reusing verified synthetic queries")
        return
    with local_server() as client:
        rows = build(
            sources, lambda req, seed, banned: complete(client, req, seed, banned), CACHE
        )
    validate(rows, sources)
    tmp = CACHE / "pending.jsonl"
    tmp.write_text("".join(row.model_dump_json() + "\n" for row in rows), encoding="utf-8")
    validate(read_queries(tmp), sources)
    tmp.replace(SYNTHETIC)
    print(f"Verified {len(rows)} held-out queries")


if __name__ == "__main__":
    main()
