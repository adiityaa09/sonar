"""Fine-tune the query tower only. The document index stays frozen."""

import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from sentence_transformers import SentenceTransformer
from torch.nn import functional as F

from app.search.embedder import REVISION, encode, new_encoder
from evals.generate import validate
from evals.queries import read_queries
from training.catalog import load_catalog
from training.data import ARTIFACTS, FIT_COUNT, PAIRS, training_sources
from training.mining import mine, validation

SEED = 42
EPOCHS = 4
BATCH = 32
LR = 3e-5
TEMPERATURE = 0.05
OUTPUT = ARTIFACTS / "minilm-v1"


def train_epoch(
    model: SentenceTransformer,
    optimizer: torch.optim.Optimizer,
    queries: list[str],
    documents: torch.Tensor,
    positives: torch.Tensor,
    negatives: torch.Tensor,
) -> float:
    # Leave dropout disabled in the frozen layers.
    model.eval()
    model[0].model.encoder.layer[-2:].train()
    total = 0.0
    for indices in torch.randperm(len(queries)).split(BATCH):
        features = model.preprocess([queries[i] for i in indices.tolist()])
        optimizer.zero_grad(set_to_none=True)
        query = F.normalize(model(features)["sentence_embedding"], dim=1)
        # The diagonal holds the true pairs. Other positives and mined tracks compete.
        candidates = torch.cat([positives[indices], negatives[indices].unique()])
        logits = query @ documents[candidates].T / TEMPERATURE
        loss = F.cross_entropy(logits, torch.arange(len(indices)))
        if not torch.isfinite(loss):
            raise ValueError("Non-finite training loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
        optimizer.step()
        total += loss.item() * len(indices)
    return total / len(queries)


def fit(output: Path = OUTPUT) -> None:
    if (output / "training.json").exists():
        raise FileExistsError("Completed run exists. Choose a new output directory.")
    start = perf_counter()
    torch.manual_seed(SEED)
    cases = read_queries(PAIRS)
    validate(cases, training_sources())
    catalog = load_catalog()
    positions = {i: pos for pos, i in enumerate(catalog.ids.tolist())}
    ids = [row.relevant_source_ids[0] for row in cases]
    positives = [positions[i] for i in ids[:FIT_COUNT]]
    if catalog.dev[positives].any():
        raise ValueError("Validation example in fit partition")
    queries = [case.query for case in cases[:FIT_COUNT]]
    dev = [case.query for case in cases[FIT_COUNT:]]
    model = new_encoder()
    if not isinstance(model, SentenceTransformer):
        raise TypeError("Expected a trainable SentenceTransformer")
    model.requires_grad_(False)
    model[0].model.encoder.layer[-2:].requires_grad_(True)
    parameters = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(parameters, lr=LR, weight_decay=0.01)

    def measure() -> dict[str, float]:
        return validation(catalog, encode(model, dev), ids[FIT_COUNT:])

    baseline = measure()
    print("Frozen validation", baseline, flush=True)
    negatives = mine(catalog, encode(model, queries), positives)
    documents = torch.from_numpy(catalog.vectors)
    history = []
    best = (-1.0, -1.0)
    for epoch in range(1, EPOCHS + 1):
        loss = train_epoch(
            model,
            optimizer,
            queries,
            documents,
            torch.tensor(positives),
            torch.from_numpy(negatives),
        )
        metrics = measure()
        history.append({"epoch": epoch, "loss": loss, **metrics})
        print(history[-1], flush=True)
        key = (metrics["nDCG@10"], metrics["MRR"])
        if key > best:
            best = key
            model.save_pretrained(str(output), create_model_card=False)
            best_epoch = epoch
    report = {
        "base_revision": REVISION,
        "pairs_sha256": hashlib.sha256(PAIRS.read_bytes()).hexdigest(),
        "seed": SEED,
        "epochs": EPOCHS,
        "batch": BATCH,
        "learning_rate": LR,
        "temperature": TEMPERATURE,
        "trainable_parameters": sum(p.numel() for p in parameters),
        "fit_queries": len(queries),
        "dev_queries": len(dev),
        "fit_documents": int((~catalog.dev).sum()),
        "dev_documents": int(catalog.dev.sum()),
        "baseline": baseline,
        "history": history,
        "best_epoch": best_epoch,
        "seconds": round(perf_counter() - start, 2),
    }
    # Reload the saved candidate before releasing the checkpoint for evaluation.
    restored = SentenceTransformer(str(output), device="cpu", local_files_only=True)
    verified = validation(catalog, encode(restored, dev), ids[FIT_COUNT:])
    if not all(np.isclose(v, history[best_epoch - 1][k]) for k, v in verified.items()):
        raise RuntimeError("Checkpoint validation mismatch")
    (output / "training.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Verified checkpoint", best_epoch, "seconds", report["seconds"])


if __name__ == "__main__":
    fit()
