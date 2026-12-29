"""Learn the audio coefficient on artist-disjoint validation rankings."""

import json

import numpy as np

from app.search.audio import DEPTH, load_audio
from app.search.checkpoint import load_checkpoint
from app.search.embedder import encode
from evals.metrics import aggregate, score
from evals.queries import read_queries
from training.catalog import load_catalog
from training.data import ARTIFACTS, DEV_COUNT, PAIRS


def choose(rows):
    metrics = {}
    for weight in (0.0, 0.025, 0.05, 0.1, 0.2, 0.4, 0.8):
        scores = []
        for target, ids, text, audio in rows:
            order = np.argsort(-(text + weight * audio), kind="stable")
            scores.append(score(ids[order].tolist(), {target}))
        metrics[weight] = aggregate(scores)
    # Always report zero as the control. Select among audio candidates only.
    best = max((w for w in metrics if w), key=lambda w: metrics[w]["nDCG@10"])
    return best, metrics


def main():
    catalog = load_catalog()
    ids = catalog.ids[catalog.dev]
    documents = catalog.vectors[catalog.dev]
    allowed = set(ids.tolist())
    cases = [q for q in read_queries(PAIRS) if q.relevant_source_ids[0] in allowed]
    if len(cases) != DEV_COUNT:
        raise ValueError("Validation set mismatch")
    model = load_checkpoint(ARTIFACTS / "minilm-v1")
    queries = encode(model, [q.query for q in cases])
    index = load_audio()
    rows = []
    for case, query, sims in zip(cases, queries, queries @ documents.T, strict=True):
        top = np.argsort(-sims, kind="stable")[:DEPTH]
        audio = index.select(ids[top]) @ query
        rows.append((case.relevant_source_ids[0], ids[top], sims[top], audio))
    weight, metrics = choose(rows)
    report = {
        "fit_tracks": int((~catalog.dev).sum()),
        "validation_queries": len(rows),
        "validation": metrics,
        "weight": weight,
    }
    (ARTIFACTS / "audio-validation.json").write_text(json.dumps(report), encoding="ascii")
    (ARTIFACTS / "audio-weight.txt").write_text(str(weight), encoding="ascii")
    print(report)


if __name__ == "__main__":
    main()
