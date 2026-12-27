import pytest

import bootstrap
from data import digest


def test_bootstrap_reuses_verified_artifacts(tmp_path, monkeypatch):
    target = tmp_path / "demo.gz"
    monkeypatch.setenv("TALLY_DEMO", str(target))
    calls = []

    def make(path):
        calls.append(path)
        path.write_bytes(b"test")
        path.with_suffix(".sha256").write_text(digest(path))

    monkeypatch.setattr(bootstrap, "build", make)
    assert bootstrap.ensure_demo() == target
    assert bootstrap.ensure_demo() == target
    assert len(calls) == 1
    target.write_bytes(b"invalid")
    with pytest.raises(ValueError, match="Invalid local release"):
        bootstrap.ensure_demo()
