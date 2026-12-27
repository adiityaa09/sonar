import hashlib
import os
import socket
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx

HOME = Path(os.getenv("HF_HOME", r"D:\hf_cache")) / "sonar"
SERVER = HOME / "llama-b13735" / "llama-server.exe"
MODEL = HOME / "qwen2.5-1.5b-instruct-q4_k_m.gguf"
CHECKSUM = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
WORKERS = 6


@contextmanager
def local_server() -> Iterator[httpx.Client]:
    """Run only the pinned CPU model on loopback for the lifetime of generation."""
    with MODEL.open("rb") as model:
        if hashlib.file_digest(model, "sha256").hexdigest() != CHECKSUM:
            raise ValueError("Unexpected model checksum")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    command = [
        str(SERVER),
        "-m",
        str(MODEL),
        "--host",
        "127.0.0.1",
        "--port",
        port,
        "-t",
        "8",
        "-np",
        str(WORKERS),
        "-c",
        str(1024 * WORKERS),
        "--no-webui",
    ]
    process = subprocess.Popen(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=90
        ) as client:
            for _ in range(120):
                if process.poll() is not None:
                    raise RuntimeError("Local llama-server stopped during startup")
                try:
                    if client.get("/health", timeout=2).is_success:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(0.5)
            else:
                raise TimeoutError("Local llama-server did not become ready")
            yield client
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=15)


def complete(client: httpx.Client, prompt: str, seed: int) -> str:
    payload = {
        "messages": [{"role": "user", "content": prompt}],
        "seed": seed,
        "temperature": 0.85,
        "max_tokens": 48,
        "stream": False,
    }
    response = client.post("/v1/chat/completions", json=payload)
    response.raise_for_status()
    message = response.json()["choices"][0]["message"]["content"]
    return message.strip().strip('"').strip()
