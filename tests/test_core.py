import numpy as np
import pytest

from data import acquire, day, validate
from forecast import MODELS, calibrate, design, fit, metrics, predict, score
from inventory import simulate
from monitor import distance


@pytest.fixture
def panel():
    y = np.random.default_rng(9).poisson(4, (5, 1200)).astype(float)
    return y, None, np.ones_like(y), np.zeros(1200)


@pytest.mark.parametrize("value", [-1, 0.1, np.nan, np.inf])
def test_invalid(value):
    with pytest.raises(ValueError):
        validate(np.array([[value]]), ["x"], [day(1)])


def test_bad_panels():
    for y, k, t in [
        (np.zeros((1, 0)), ["x"], []),
        (np.ones((2, 1)), ["a", "a"], [day(1)]),
        (np.ones((1, 1)), ["a"], [day(2)]),
    ]:
        with pytest.raises(ValueError):
            validate(y, k, t)
    validate(np.zeros((1, 1)), ["a"], [day(1)])


def test_bad_download(tmp_path):
    path = tmp_path / "bad"
    path.write_bytes(b"bad")
    with pytest.raises(ValueError):
        acquire(path)


def test_no_future(panel):
    x = design(panel, 1060)
    coef = fit(panel, 1060, 10)
    p = [predict(panel, 1060, m, coef) for m in MODELS]
    w = calibrate(panel, 1100, MODELS[0], None)
    panel[0][:, 1100:] = 5000
    np.testing.assert_equal(w, calibrate(panel, 1100, MODELS[0], None))
    panel[0][:, 1060:] = 123456
    np.testing.assert_equal(coef, fit(panel, 1060, 10))
    np.testing.assert_equal(x, design(panel, 1060))
    for a, m in zip(p, MODELS):
        np.testing.assert_equal(a, predict(panel, 1060, m, coef))


def test_missing(panel):
    with pytest.raises(ValueError):
        design(panel, 1190)
    with pytest.raises(ValueError):
        predict(panel, 8, MODELS[0])
    panel[0][:, 1000] = np.nan
    p = predict(panel, 1000, MODELS[0])
    assert score(panel, 1000, p, 4, 1027) is None
    with pytest.raises(ValueError):
        score(panel, 1000, p, 4, 1028)


def test_metrics():
    a = np.array([0, 2])
    m = metrics(a, np.array([1, 2]), 0)
    assert m["wape"] == m["bias"] == m["mae"] == m["coverage"] == 0.5
    assert metrics(a * 0, a, 0)["wape"] is None
    assert distance(a, a[::-1]) == 0 and distance(a, a + 2) == 2


def test_inventory():
    a = np.array([[2, 5], [0, 0]])
    s = simulate(a, a * 0, np.zeros(2), lead=2, cover=np.array([3, 2]))
    assert s["lost"] == 4 and s["ending"] == 2 and s["stockouts"] == 1
    assert s["cost"] == pytest.approx(12.25)
    assert simulate(a * 0, a, np.zeros(2))["fill"] is None


def test_schema_guard(tmp_path, monkeypatch):
    import zipfile

    import data

    # Simulated malformed source after the integrity layer.
    tmp = tmp_path / "fixture.zip"
    with zipfile.ZipFile(tmp, "w") as z:
        z.writestr("calendar.csv", "date\n2011-01-29\n")
        z.writestr("sales_train_evaluation.csv", "sku,location,units\n")
    monkeypatch.setattr(data, "acquire", lambda path: None)
    with pytest.raises(ValueError, match="sales schema"):
        data.ingest(tmp)


def test_stable_vs_shift():
    from monitor import signals

    y = np.ones((2, 1000))
    p = (y, np.array([["a", "a", "food"], ["b", "b", "home"]]), None, None)
    assert all(x == 0 for x in signals(p, 1000).values())
    # Labelled synthetic sensor shift, not part of the study.
    y[0, -28:] = 11
    out = signals(p, 1000)
    assert out["Sales"] == out["Residual"] == 5
    assert out["Category share"] > 0


def test_trial_clock():
    from monitor import replay

    y = np.ones((2, 1941))
    p = (y, np.array([["a", "a", "food"], ["b", "b", "home"]]), None, None)
    result = replay(p)
    assert not result["alerts"]
    y[:, 1801:] = 99
    assert result == replay(p)
    assert [w["age_days"] for w in result["windows"]] == [0, 28, 56, 84, 112, 140]


def test_research_recipes():
    from research import allocate, sba

    y = np.array([[1.0, 1.0], [0.0, 0.0], [3.0, 3.0]])
    assert np.all(sba(y)[1] == 0)
    assert np.allclose(sba(y)[0], 0.95)
    local = np.ones((3, 28))
    local[1] = 0
    p = allocate(y, np.array(["item", "empty", "item"]), local)
    assert np.allclose(p.sum(0), local.sum(0))
    assert np.allclose(p[0], 0.5)


def test_interval_score():
    a = np.array([0.0, 10.0])
    p = np.array([0.0, 7.0])
    stats = metrics(a, p, 2)
    assert stats["coverage"] == 0.5
    assert stats["mean_width"] == 3
    assert stats["interval_score"] == 13
