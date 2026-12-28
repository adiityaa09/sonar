"""Evaluate a frozen candidate once, using the original test file and search protocol."""

import hashlib
import json
from pathlib import Path

from app.search.checkpoint import load_checkpoint, verify_checkpoint
from evals.evaluate import DEPTH, evaluate
from evals.generate import held_out_sample, validate
from evals.queries import ROOT, SYNTHETIC, read_queries
from training.data import ARTIFACTS, PAIRS


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    path = ARTIFACTS / "minilm-v1"
    training = verify_checkpoint(path)
    if digest(PAIRS) != training["pairs_sha256"]:
        raise ValueError("Training file changed after selection")
    baseline = json.loads((ROOT / "results/baseline.json").read_text(encoding="utf-8"))
    if digest(SYNTHETIC) != baseline["query_sha256"] or DEPTH != baseline["retrieval_depth"]:
        raise ValueError("Benchmark does not match the frozen baseline")
    cases = read_queries(SYNTHETIC)
    validate(cases, held_out_sample())
    pairs = read_queries(PAIRS)
    if {r.query.casefold() for r in pairs} & {r.query.casefold() for r in cases}:
        raise ValueError("Exact query overlap across splits")
    if {r.relevant_source_ids[0] for r in pairs} & {r.relevant_source_ids[0] for r in cases}:
        raise ValueError("Source overlap across splits")

    result = evaluate(cases, encoder=load_checkpoint(path))
    if (
        result["corpus_size"] != baseline["corpus_size"]
        or result["queries"] != baseline["queries"]
    ):
        raise ValueError("Benchmark size changed")
    if result["metrics"]["keyword"] != baseline["metrics"]["keyword"]:
        raise ValueError("Keyword control changed")
    report = {
        "training": training,
        "weights_sha256": digest(path / "model.safetensors"),
        "query_sha256": baseline["query_sha256"],
        "retrieval_depth": DEPTH,
        "baseline": baseline["metrics"],
        "candidate": result,
    }
    out = ROOT / "results/phase2.json"
    out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
