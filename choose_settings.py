"""Pick the step sizes of every controller on simulated links only.

The score of a case is the goodput as a share of the ideal, times limit / loss
when the limit is broken. The outer loops and the scaled margin may use
their best step for every delay. The priced controller gets one setting for all.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed

from riskamc import data
from riskamc.channel import random_link, simulate
from riskamc.control import Margin, Priced, loss_table, run, scores
from riskamc.forecast import Linear

OUT = Path(__file__).parent / "results/settings.json"
DELAYS = (1, 2, 5, 10)
STEPS = (0.03, 0.1, 0.3, 1.0, 3.0)
GRID = [("outer loop", s, None) for s in STEPS] \
    + [("eased outer loop", s, None) for s in STEPS] + [("scaled margin", s, None) for s in STEPS] \
    + [("priced", a, b) for a in (0.01, 0.03, 0.1, 0.3, 1.0) for b in (0.03, 0.1, 0.3)]


def controller(kind, a, b):
    return {"outer loop": lambda: Margin(1, a), "eased outer loop": lambda: Margin(1, a, ease=True),
            "scaled margin": lambda: Margin(1.5, a, "s"),
            "priced": lambda: Priced(a, b)}[kind]()


def case(delay, k):
    """One simulated link of ten minutes, unseen by the forecaster."""
    fit, tune = (data.random_simulation(delay, np.random.default_rng([90, i]), links=20) for i in (0, 1))
    model = Linear(delay).fit(fit, tune)
    rng = np.random.default_rng([91, k])
    link = random_link(rng)
    db = 10 * np.log10(simulate(max(link.rytov, 0.05), link.tau, 600, rng=rng))
    X, future = data.windows(db.reshape(-1, data.FINE), delay)
    snr, limit = (v.ravel() for v in np.meshgrid([8.0, 12.0, 16.0], [0.01, 0.05]))
    f, table = model.predict(X), loss_table(future, snr)
    out = {}
    for g in GRID:
        modes, losses, _ = run(controller(*g), f, table, delay, snr, limit)
        out[g] = np.mean([r["of_ideal"] * min(1, l / max(r["loss"], 1e-9)) for r, l in zip(scores(modes, losses, table), limit)])
    return delay, out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--jobs", type=int, default=2)
    done = Parallel(n_jobs=p.parse_args().jobs)(delayed(case)(d, k) for d in DELAYS for k in range(8))
    mean = {(d, g): np.mean([o[g] for dd, o in done if dd == d]) for d in DELAYS for g in GRID}
    best = {}
    for kind in ("outer loop", "eased outer loop", "scaled margin"):
        best[kind] = {d: max((g for g in GRID if g[0] == kind), key=lambda g: mean[d, g])[1] for d in DELAYS}
    best["priced"] = max((g for g in GRID if g[0] == "priced"), key=lambda g: sum(mean[d, g] for d in DELAYS))[1:]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(best, indent=1))
    for g in GRID:
        print(g, " ".join(f"{100 * mean[d, g]:5.1f}" for d in DELAYS))
    print(best)


if __name__ == "__main__":
    main()
