import json
from pathlib import Path

import pytest

from app.search import checkpoint


def test_checkpoint_requires_matching_base(tmp_path: Path) -> None:
    (tmp_path / "training.json").write_text(json.dumps({"base_revision": "wrong"}))
    (tmp_path / "model.safetensors").touch()
    with pytest.raises(ValueError):
        checkpoint.verify_checkpoint(tmp_path)


def test_opt_in(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("SONAR_QUERY_MODEL", raising=False)
    monkeypatch.setattr(checkpoint, "get_encoder", lambda: "base")
    monkeypatch.setattr(checkpoint, "load_checkpoint", lambda path: path)
    checkpoint._configured_encoder.cache_clear()
    try:
        assert checkpoint.query_encoder() == "base"
        monkeypatch.setenv("SONAR_QUERY_MODEL", str(tmp_path))
        checkpoint._configured_encoder.cache_clear()
        assert checkpoint.query_encoder() == tmp_path
    finally:
        checkpoint._configured_encoder.cache_clear()
