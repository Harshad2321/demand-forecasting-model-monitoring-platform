"""Single-cycle lost-sales simulation. All policy parameters are hypothetical."""

import numpy as np


def simulate(a, p, width, lead=7, buffer=0.5, cover=5, holding=0.05, shortage=3):
    # Same initial stock for every strategy, from trailing daily sales supplied separately.
    demand = a[:, :lead].sum(1)
    expected = p[:, :lead].sum(1)
    target = np.ceil(expected + width.ravel() * np.sqrt(lead) * buffer)
    opening = np.asarray(cover)
    order = np.maximum(0, target - opening)
    supply = opening + order
    lost = np.maximum(0, demand - supply)
    closing = np.maximum(0, supply - demand)
    daily = np.maximum(0, supply[:, None] - a[:, :lead].cumsum(1))
    carrying = float(daily.sum() * holding)
    ordering = float((order > 0).sum() * 2)
    penalty = float(lost.sum() * shortage)
    return dict(
        fill=float(1 - lost.sum() / demand.sum()) if demand.sum() else None,
        stockouts=int((lost > 0).sum()),
        lost=float(lost.sum()),
        ending=float(closing.sum()),
        average=float(daily.sum(0).mean()),
        holding=carrying,
        ordering=ordering,
        penalty=penalty,
        cost=carrying + ordering + penalty,
        orders=order.tolist(),
    )
