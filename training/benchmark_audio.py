import json

from app.search.audio import DEPTH, audio_bundle
from evals.evaluate import DEPTH as TEST_DEPTH
from evals.evaluate import evaluate
from evals.queries import ROOT, SYNTHETIC, read_queries
from training.compare import digest
from training.data import ARTIFACTS, PAIRS


def main():
    results = ROOT / "results"
    phase2 = json.loads((results / "phase2.json").read_text(encoding="utf8"))
    if digest(SYNTHETIC) != phase2["query_sha256"] or DEPTH != TEST_DEPTH:
        raise ValueError("Benchmark changed")
    if digest(PAIRS) != phase2["training"]["pairs_sha256"]:
        raise ValueError("Training pairs changed")
    if digest(ARTIFACTS / "minilm-v1/model.safetensors") != phase2["weights_sha256"]:
        raise ValueError("Query model changed")
    report = json.loads((ARTIFACTS / "audio-validation.json").read_text(encoding="ascii"))
    model, index, weight = audio_bundle()
    if weight != report["weight"]:
        raise ValueError("Selected weight changed")
    result = evaluate(read_queries(SYNTHETIC), encoder=model, audio=(index, weight))
    if result["metrics"]["vector"] != phase2["candidate"]["metrics"]["vector"]:
        raise ValueError("Phase 2 vector scores changed")
    report.update(test=result, depth=DEPTH, query_sha256=phase2["query_sha256"])
    (results / "phase3.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    print(result)


if __name__ == "__main__":
    main()
