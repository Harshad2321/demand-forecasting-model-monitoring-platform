import secrets
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

import app
import pipeline
import registry as r
from data import digest


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "ROOT", tmp_path)
    monkeypatch.setattr(pipeline, "ROOT", tmp_path)
    key = secrets.token_hex(16)
    monkeypatch.setenv("TALLY_KEY", key)
    with TestClient(app.app) as c:
        c.headers["Authorization"] = "Bearer " + key
        yield c


def test_routing(client):
    def post(action, v=""):
        return client.post("/api/operations/" + action, params={"version": v})

    def live():
        return client.get("/ready").json()["version"]

    assert live() == "demo-3"
    assert post("promote", "demo-4").status_code == 409
    assert post("retire", "demo-1").status_code == 409
    assert post("rollback").is_success and live() == "demo-1"
    assert post("rollback").status_code == 409
    assert post("promote", "demo-6").status_code == 409
    assert post("promote", "demo-3").is_success and live() == "demo-3"
    assert post("promote", "demo-3").status_code == 409
    assert post("ack", "1").is_success
    assert post("retire", "demo-2").is_success
    assert post("promote", "demo-2").status_code == 409
    assert post("ack", "7").status_code == 404
    assert "1" in client.get("/api/catalog").json()["ack"]
    client.headers.clear()
    assert post("rollback").status_code == 403
    assert live() == "demo-3"


@pytest.mark.parametrize(
    "query,code",
    [
        ("item=invalid", 404),
        ("version=bad", 404),
        ("horizon=0", 422),
        ("horizon=29", 422),
        ("buffer=nan", 422),
        ("unexpected=x", 422),
    ],
)
def test_validation(client, query, code):
    assert client.get("/api/forecast?" + query).status_code == code


def test_delayed(client):
    data = client.post(
        "/api/batch",
        json=[
            {"asof": 0},
            {"store": "CA_1", "asof": 2, "version": "demo-1"},
            {"asof": 10},
        ],
    ).json()
    assert data[0]["metrics"] is data[0]["scenario"] is None
    assert len(data[1]["actual"]) == 2 and data[1]["metrics"]["count"] == 60
    assert data[1]["name"] == "Weekly naive"
    assert data[2]["metrics"]["count"] == 3000
    assert data[0]["forecast"] == data[2]["forecast"]
    assert client.post("/api/batch", json=[{}] * 21).status_code == 422


def test_integrity(client, tmp_path):
    path = tmp_path / "bad.gz"
    path.write_bytes(b"broken")
    with pytest.raises(ValueError):
        r.load(str(path), "0")
    with r.connection(True) as db:
        with pytest.raises(FileNotFoundError):
            r.register(db, path, "test")
    assert client.get("/ready").is_success


def test_failure(client, monkeypatch):
    def fail(path):
        raise RuntimeError()

    monkeypatch.setattr(pipeline, "ingest", fail)
    assert client.post("/api/operations/retrain").status_code == 503
    assert client.post("/api/operations/retrain").status_code == 409
    assert client.get("/api/catalog").json()["jobs"][0][1] == "failed"
    assert client.get("/ready").json()["version"] == "demo-3"


def test_release(client):
    with r.connection() as db:
        v, d, m = r.resolve(db)
        assert v == "demo-3" and d["monitor"]["alerts"][0]["signal"] == "WAPE trend"
        assert len(d["monitor"]["windows"]) == 6
        assert m["test"]["wape"] == pytest.approx(0.38573421656834633)
        assert np.isclose(
            sum(client.get("/api/forecast").json()["forecast"]),
            np.array(m["forecast"]).sum(),
        )


@pytest.mark.skipif(not Path("m5.zip").exists(), reason="requires pinned archive")
def test_full_retraining(client):
    assert client.post("/api/operations/retrain").is_success
    state = client.get("/api/catalog").json()
    assert len(state["versions"]) == 12 and state["live"] == "demo-3"
    with r.connection() as db:
        v, d, m = r.resolve(db, state["versions"][8]["id"])
        assert d["code"]["pipeline.py"] == digest("pipeline.py")
        assert m["test"] == r.resolve(db)[2]["test"]
    assert client.post("/api/operations/promote?version=" + v).status_code == 409


def test_scenario_conservation(client):
    view = client.get("/api/forecast?state=TX&cover=3&lead=14&horizon=7").json()
    rows = view["rows"]
    assert sum(row["short"] for row in rows) == view["scenario"]["lost"]
    assert sum(row["surplus"] for row in rows) == view["scenario"]["ending"]
    assert all(row["short"] * row["surplus"] == 0 for row in rows)
    assert view["lead"] == 7
    assert len(view["weeks"]) == 1 and len(view["stores"]) == 3


def test_cached_release_switch(client):
    old = client.get("/api/forecast").json()
    client.post("/api/operations/rollback").raise_for_status()
    assert client.get("/api/forecast").json()["forecast"] != old["forecast"]
    assert client.get("/api/forecast?version=demo-3").json() == old


def test_invalid_registration(client, tmp_path):
    import gzip
    import json

    data = json.loads(gzip.decompress(Path("demo.gz").read_bytes()))
    data["models"][1]["validation"]["wape"] = float("nan")
    p = tmp_path / "bad.gz"
    p.write_bytes(gzip.compress(json.dumps(data).encode()))
    p.with_suffix(".sha256").write_text(digest(p))
    with pytest.raises(ValueError), r.connection(True) as db:
        r.register(db, p, "test")
    assert len(client.get("/api/catalog").json()["versions"]) == 6


def test_demo_provenance():
    d = r.load("demo.gz", digest("demo.gz"))
    assert all(digest(path) == sha for path, sha in d["code"].items())
