import httpx

from app.llm.runtime import CHECKSUM as CHECKSUM
from app.llm.runtime import MODEL as MODEL
from app.llm.runtime import WORKERS as WORKERS
from app.llm.runtime import local_server as local_server


def block_tokens(client: httpx.Client, forbidden: set[str]) -> dict[str, int]:
    """Suppress word starts for the metadata terms, then validate whole words."""
    variants = sorted(
        {
            prefix + variant
            for word in forbidden
            for variant in (word, word.title(), word.upper())
            for prefix in ("", " ")
        }
    )
    # A delimiter lets us tokenize the variants in a single local round trip.
    payload = {"content": "\n".join(variants), "add_special": False, "with_pieces": True}
    reply = client.post("/tokenize", json=payload)
    reply.raise_for_status()
    bias = {}
    start = True
    for part in reply.json()["tokens"]:
        piece = part["piece"]
        if start and isinstance(piece, str) and piece.strip():
            bias[str(part["id"])] = -100
        start = isinstance(piece, str) and piece.endswith("\n")
    return bias


def complete(client: httpx.Client, prompt: str, seed: int, forbidden: set[str]) -> str:
    payload = {
        "messages": [{"role": "user", "content": prompt}],
        "seed": seed,
        "temperature": 0.85,
        "logit_bias": block_tokens(client, forbidden),
        "max_tokens": 48,
        "stream": False,
    }
    response = client.post("/v1/chat/completions", json=payload)
    response.raise_for_status()
    message = response.json()["choices"][0]["message"]["content"]
    return message.strip().strip('"').strip()
