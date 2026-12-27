"""Direct multi-step forecasts. t is a count of observed days, never a target index in history."""

import numpy as np

H = 28
MODELS = (
    "Weekly naive",
    "Mean 28",
    "Weekday 56",
    "Ridge 10",
    "Ridge 1000",
    "Last value",
)


def features(history, snap, event):
    n, t = history.shape
    if (
        not np.isfinite(snap).all()
        or not np.isfinite(event).all()
        or not np.isfinite(history).all()
    ):
        raise ValueError("Missing feature data")
    if t < 364 or snap.shape != (n, H) or event.shape != (H,):
        raise ValueError("history or future calendar incomplete")
    weekday = np.arange(H) % 7
    base = history[:, -56:].mean(1, keepdims=True)
    cols = [
        np.ones((n, H)),
        base,
        history[:, -7:].mean(1, keepdims=True),
        history[:, -28:].mean(1, keepdims=True),
        history[:, -56:].std(1, keepdims=True),
        history[:, -7:][:, weekday],
        history[:, -56:].reshape(n, 8, 7).mean(1)[:, weekday],
        history[:, -364:-336],
        snap * base,
        event * base,
        (history[:, -56:] == 0).mean(1, keepdims=True),
        base * np.sin((t + np.arange(H)) * 2 * np.pi / 365.25),
        base * np.cos((t + np.arange(H)) * 2 * np.pi / 365.25),
    ]
    return np.stack(np.broadcast_arrays(*cols), axis=-1)


def design(panel, t):
    y, _, s, e = panel
    return features(y[:, :t], s[:, t : t + H], e[t : t + H])


def fit(panel, end, penalty):
    gram = 0
    rhs = 0
    for t in range(end - H, 899, -14):
        x = design(panel, t)
        x = x.reshape(-1, x.shape[-1])
        gram += x.T @ x
        rhs += x.T @ panel[0][:, t : t + H].ravel()
    return np.linalg.solve(gram + penalty * np.eye(len(rhs)), rhs)


def predict(panel, t, name, coef=None):
    y = panel[0][:, :t]
    if y.shape[1] != t or t < 56:
        raise ValueError("insufficient history")
    if name == MODELS[0]:
        return np.tile(y[:, -7:], 4)
    if name == MODELS[1]:
        return np.repeat(y[:, -28:].mean(1, keepdims=True), H, 1)
    if name == MODELS[2]:
        return np.tile(y[:, -56:].reshape(len(y), 8, 7).mean(1), 4)
    if name == MODELS[-1]:
        return np.repeat(y[:, -1:], H, 1)
    if name not in MODELS or coef is None:
        raise ValueError("unregistered model")
    return np.maximum(design(panel, t) @ coef, 0)


def metrics(a, p, width):
    err = p - a
    total = a.sum()
    lo = np.maximum(0, p - width)
    hi = p + width
    # Central 90% interval score penalizes undercoverage and unnecessarily wide bands.
    return dict(
        interval_score=float(
            np.mean(hi - lo + 20 * np.maximum(lo - a, 0) + 20 * np.maximum(a - hi, 0))
        ),
        mean_width=float(np.mean(hi - lo)),
        wape=float(abs(err).sum() / total) if total else None,
        bias=float(err.sum() / total) if total else None,
        mae=float(abs(err).mean()),
        rmse=float(np.sqrt((err**2).mean())),
        coverage=float((abs(err) <= width).mean()),
        count=int(a.size),
    )


def calibrate(panel, end, name, coef):
    blocks = []
    for t in range(end - 6 * H, end, H):
        p = predict(panel, t, name, coef)
        blocks.append(abs(p - panel[0][:, t : t + H]))
    return np.quantile(np.concatenate(blocks, axis=1), 0.9, axis=1, method="higher")[
        :, None
    ]


def score(panel, t, p, width, asof):
    if asof < t + H:
        return None
    a = panel[0][:, t : t + H]
    if a.shape != p.shape or not np.isfinite(a).all():
        raise ValueError("missing actuals")
    return metrics(a, p, width)


def segments(a, p, w, k, history):
    out = {}
    for col, field in enumerate(["item", "store", "category", "state"]):
        for val in np.unique(k[:, col]):
            mask = k[:, col] == val
            out[field + "." + val] = metrics(a[mask], p[mask], w[mask])
    for h in range(4):
        sl = slice(h * 7, h * 7 + 7)
        out[f"week.{h + 1}"] = metrics(a[:, sl], p[:, sl], w)
    for name, mask in {
        "intermittent": (history == 0).mean(1) > 0.5,
        "high": history.mean(1) >= 10,
    }.items():
        if mask.any():
            out[name] = metrics(a[mask], p[mask], w[mask])
    scale = np.mean((history[:, 7:] - history[:, :-7]) ** 2, axis=1)
    ok = scale > 0
    out["mean_rmsse"] = float(
        np.sqrt(np.mean((a - p) ** 2, axis=1)[ok] / scale[ok]).mean()
    )
    for i, field in [(0, "item"), (1, "store"), (3, "state")]:
        groups = [k[:, i] == v for v in np.unique(k[:, i])]
        out["bottom_up_" + field] = float(
            sum(abs((a[g] - p[g]).sum(0)).sum() for g in groups) / a.sum()
        )
    return out
