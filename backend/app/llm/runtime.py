import hashlib
import os
import socket
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx
from pydantic import SecretStr

HOME = Path(os.getenv("HF_HOME", r"D:\hf_cache")) / "sonar"
SERVER = HOME / "llama-b13735" / "llama-server.exe"
MODEL = HOME / "qwen2.5-1.5b-instruct-q4_k_m.gguf"
CHECKSUM = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
WORKERS = 6


@contextmanager
def local_server(key: SecretStr | None = None) -> Iterator[httpx.Client]:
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
    env = os.environ.copy()
    headers = {}
    if key:
        env["LLAMA_API_KEY"] = key.get_secret_value()
        headers["Authorization"] = "Bearer " + key.get_secret_value()
    else:
        env.pop("LLAMA_API_KEY", None)
    process = subprocess.Popen(
        command,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=90, headers=headers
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
