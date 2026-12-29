"""What if the reported power is noisy, or wrong by a constant?

The forecaster learned from random simulated links and the delay is 100 ms.
Errors are added to the reports only. The losses stay true.
"""
import csv
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed

from riskamc import data
from riskamc.control import loss_table, run, scores
from riskamc.forecast import Linear
from run_experiments import LIMITS, SNRS, controllers

OUT = Path(__file__).parent / "results/stress.csv"
DELAY = 5
ERRORS = {"none": (0, 0), "noise of 0.3 dB": (0, 0.3), "1 dB too high": (1, 0), "2 dB too high": (2, 0), "2 dB too low": (-2, 0)}
TESTED = ("outer loop", "eased outer loop", "price only", "priced")


def test(link):
    model = Linear(DELAY).fit(*data.examples("random simulation", link, DELAY))
    X, future = data.windows(data.split(data.load()[link])[2], DELAY)
    snr, limit = (v.ravel() for v in np.meshgrid(SNRS, LIMITS))
    table, rows = loss_table(future, snr), []
    for error, (bias, noise) in ERRORS.items():
        report = X + bias + np.random.default_rng(0).normal(0, noise, len(X) + data.HISTORY - 1)[
            np.arange(len(X))[:, None] + np.arange(data.HISTORY)]  # a slot keeps its error while it moves through the window
        forecast = model.predict(report)
        every = controllers(DELAY, "linear")
        for name in TESTED:
            modes, losses, _ = run(every[name], forecast, table, DELAY, snr, limit)
            rows += [{"error": error, "controller": name, "link": link, "snr": s, "limit": l, "loss": r["loss"],
                      "of_ideal": r["of_ideal"]} for s, l, r in zip(snr, limit, scores(modes, losses, table))]
    return rows


if __name__ == "__main__":
    rows = sum(Parallel(n_jobs=2)(delayed(test)(k) for k in data.LINKS), [])
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in r.items()} for r in rows)
    for error in ERRORS:
        for name in TESTED:
            for l in LIMITS:
                v = np.array([(r["loss"], r["of_ideal"]) for r in rows if (r["error"], r["controller"], r["limit"]) == (error, name, l)])
                print(f"{error:16s} {name:17s} {l:.0%}  within {np.mean(v[:, 0] <= 1.1 * l):4.0%}  highest loss {v[:, 0].max():6.2%}  goodput {v[:, 1].mean():.1%}")
