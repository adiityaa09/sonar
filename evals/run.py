import argparse
import hashlib
import json

from app.search.embedder import MODEL, REVISION
from app.search.fusion import CANDIDATES
from evals.evaluate import DEPTH, evaluate
from evals.generate import held_out_sample, validate
from evals.local import CHECKSUM
from evals.local import MODEL as GENERATOR
from evals.queries import MANUAL, ROOT, SYNTHETIC, read_queries


def markdown(result: dict) -> str:
    lines = [
        "# Sonar retrieval baselines",
        "",
        f"Evaluated {result['queries']} {result['dataset']} queries against "
        f"{result['corpus_size']:,} held-out tracks. Each query has equal weight.",
        "",
        "| Mode | Recall@10 | MRR | nDCG@10 | Queries with a top-10 hit |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for mode, metrics in result["metrics"].items():
        hits = result["queries_with_top_10_hit"][mode]
        lines.append(
            f"| {mode} | {metrics['Recall@10']:.6f} | {metrics['MRR']:.6f} | "
            f"{metrics['nDCG@10']:.6f} | {hits} |"
        )
    lines.extend(
        [
            "",
            f"MRR uses the first relevant rank in up to {DEPTH} returned hits. "
            "Missing hits score zero. Hybrid fuses the first 50 from each list.",
            "See [evaluation protocol](../evals/README.md) for limitations.",
        ]
    )
    if result["dataset"] == "synthetic":
        lines.extend(
            [
                "",
                "Each source track is the only known positive. Other good matches",
                "can count as misses. Sampling requires both tags and a known genre.",
                "These scores measure source recovery on this sample, not listener",
                "satisfaction. Manual judgments are reported separately when available.",
            ]
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manual", action="store_true")
    manual = parser.parse_args().manual
    path = MANUAL if manual else SYNTHETIC
    cases = read_queries(path)
    if not manual:
        validate(cases, held_out_sample())
    result = {
        "dataset": "manual" if manual else "synthetic",
        "query_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "split": "test",
        "retrieval_depth": DEPTH,
        "rrf_candidates": CANDIDATES,
        "encoder": MODEL,
        "encoder_revision": REVISION,
        **evaluate(cases),
    }
    if not manual:
        result.update(generator=GENERATOR.name, generator_sha256=CHECKSUM)
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    target = out / ("manual.json" if manual else "baseline.json")
    report = ROOT.parent / "docs" / ("results_manual.md" if manual else "results.md")
    target.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    report.write_text(markdown(result), encoding="utf-8")
    print(markdown(result))


if __name__ == "__main__":
    main()
