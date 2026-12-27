"""Historical monitoring with equal-length windows aligned by weekday and retail year."""

import numpy as np

from data import day
from forecast import MODELS, H, calibrate, metrics, predict, score


def distance(a, b):
    return float(abs(np.sort(a.ravel()) - np.sort(b.ravel())).mean())


def signals(panel, t):
    y, k, *_ = panel

    def window(end):
        return y[:, end - H : end]

    def residual(end):
        return window(end) - predict(panel, end - H, MODELS[0])

    a, b = window(t), window(t - 364)

    def mix(x):
        totals = np.array([x[k[:, 2] == c].sum() for c in np.unique(k[:, 2])])
        return totals / max(totals.sum(), 1)

    return {
        "Sales": distance(a, b),
        "Trailing mean": distance(a.mean(1), b.mean(1)),
        "Residual": distance(residual(t), residual(t - 364)),
        "Category share": float(abs(mix(a) - mix(b)).sum() / 2),
    }


def replay(panel):
    name = MODELS[0]
    width = calibrate(panel, 1633, name, None)
    reference = [signals(panel, t) for t in range(933, 1634, H)]
    limits = {
        key: float(np.quantile([r[key] for r in reference], 0.95, method="higher"))
        for key in reference[0]
    }
    limits["WAPE"] = float(
        np.quantile(
            [
                score(panel, t, predict(panel, t, name), width, 1633)["wape"]
                for t in range(905, 1633, H)
            ],
            0.95,
            method="higher",
        )
    )
    events = []
    alerts = []
    for t in range(1633, 1801, H):
        issued = predict(panel, t, name)
        end = t + H
        actual = score(panel, t, issued, width, end)
        keys = panel[1]
        observed = panel[0][:, t:end]
        groups = {}
        if keys.shape[1] >= 4:
            for col in (1, 2, 3):
                for label in np.unique(keys[:, col]):
                    mask = keys[:, col] == label
                    groups[str(label)] = metrics(
                        observed[mask], issued[mask], width[mask]
                    )
        stats = signals(panel, end)
        stats["WAPE"] = actual["wape"]
        events.append(
            dict(
                origin=t,
                through=day(end),
                version="seasonal-1633",
                age_days=t - 1633,
                groups=groups,
                zero_share=float((observed == 0).mean()),
                missing_share=float(np.isnan(observed).mean()),
                stats=stats,
                metrics=actual,
            )
        )
        for key, val in stats.items():
            if val > limits[key]:
                alerts.append(
                    dict(
                        id=len(alerts) + 1,
                        date=day(end),
                        signal=key,
                        value=val,
                        limit=limits[key],
                        severity="High" if key == "WAPE" else "Review",
                        guide="Check zero runs, closures and seasonal events. Compare store errors before retraining."
                        if key == "WAPE"
                        else "Compare state and category mix against the aligned prior year. Verify availability and calendar effects.",
                    )
                )
    errors = [r["metrics"]["wape"] for r in events]
    if len(errors) >= 6 and np.all(np.diff(errors[-6:]) > 0):
        alerts.append(
            dict(
                id=len(alerts) + 1,
                date=events[-1]["through"],
                signal="WAPE trend",
                value=errors[-1],
                limit=errors[-6],
                severity="High",
                guide="Six rising windows. Inspect holiday effects and state bias, then backtest a challenger. Reference is the first window.",
            )
        )
    return dict(
        windows=events,
        limits=limits,
        alerts=alerts,
        model=name,
        reference=len(reference),
    )
