from evals.generate import build, validate
from evals.local import complete, local_server
from evals.queries import read_queries
from training.data import ARTIFACTS, PAIRS, training_sources


def main() -> None:
    sources = training_sources()
    if PAIRS.exists():
        validate(read_queries(PAIRS), sources)
        print("Reusing validated training pairs")
        return
    with local_server() as client:
        rows = build(
            sources,
            lambda req, seed, banned: complete(client, req, seed, banned),
            ARTIFACTS / "generation",
        )
    tmp = PAIRS.with_suffix(".tmp")
    tmp.write_text("".join(row.model_dump_json() + "\n" for row in rows), encoding="utf-8")
    validate(read_queries(tmp), sources)
    tmp.replace(PAIRS)
    print(f"Verified {len(rows)} unique training-side pairs")


if __name__ == "__main__":
    main()
