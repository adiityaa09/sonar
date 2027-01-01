"""Small editorial smoke test. The judgments overlap the manually tagged catalog."""

import json
from pathlib import Path

from app.api.discover import RequestBody, discover
from app.search.mainstream_rank import encoders, rank
from evals.metrics import aggregate, score

# Deliberately small hand-picked targets. Count absent targets as misses.
CASES = [
    (
        "sad Hindi songs for a late night drive",
        ("channa mereya", "tum hi ho", "agar tum saath ho"),
    ),
    ("Bollywood wedding dance", ("param sundari", "ghoomar", "chaleya")),
    ("romantic Hindi music", ("kesariya", "apna bana le", "teri ore")),
    ("Punjabi gym motivation", ("winning speech", "born to shine", "g.o.a.t.")),
    ("Punjabi dance party", ("tauba tauba", "softly", "kini kini")),
    ("Punjabi love songs", ("lover", "do you know", "admiring you")),
    ("synth pop for driving at night", ("starboy", "blinding lights")),
    ("dance floor disco party", ("levitating", "dance the night", "don't start now")),
    ("sad piano after a breakup", ("someone like you", "the scientist", "easy on me")),
    ("quiet rock ballad", ("the scientist", "fix you")),
]


def main():
    scores = {key: [] for key in ("catalog", "original", "minilm-v1", "tuned_without_tags")}
    covered = changed = tagged = total = 0
    for query, targets in CASES:
        result = discover(RequestBody(query=query))
        if result.ranking != "minilm-v1" or result.partial:
            raise RuntimeError("Full retrieval and trained model required")
        catalog = sorted(result.songs, key=lambda s: s.catalog_rank)
        tuned, base = encoders()
        plain = [catalog[i] for i in rank(query, catalog, tuned, base, use_tags=False)]
        original = [catalog[i] for i in rank(query, catalog, base, base)]
        relevant = {s.id for s in catalog if s.title.casefold().startswith(targets)}
        covered += bool(relevant)
        changed += catalog[:5] != result.songs[:5]
        tagged += sum(bool(s.cues) for s in catalog)
        total += len(catalog)
        for key, rows in [
            ("catalog", catalog),
            ("original", original),
            ("tuned_without_tags", plain),
            ("minilm-v1", result.songs),
        ]:
            ids = [s.id for s in rows]
            metrics = score(ids, relevant or {-1})
            metrics["hit@5"] = float(bool(set(ids[:5]) & relevant))
            scores[key].append(metrics)
    report = {
        "cases": len(CASES),
        "covered": covered,
        "changed_top5": changed,
        "candidate_appearances": total,
        "tagged_appearances": tagged,
        "metrics": {key: aggregate(values) for key, values in scores.items()},
    }
    raw = json.dumps(report, indent=2, allow_nan=False)
    Path(__file__).with_name("results").joinpath("phase5.json").write_text(
        raw + "\n", encoding="utf8"
    )
    print(raw)


if __name__ == "__main__":
    main()
