"""Test every controller on the last 40% of every record.

python run_experiments.py            full study
python run_experiments.py --quick    two records, one delay, linear forecaster

Finished parts are kept in results/parts. Delete that folder after changing the code.
"""
import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed

from riskamc import data
from riskamc.control import Limited, Margin, Priced, loss_table, run, scores
from riskamc.forecast import FORECASTERS

OUT = Path(__file__).parent / "results"
SETTINGS = json.loads((OUT / "settings.json").read_text())
SNRS, LIMITS, DELAYS = (6.0, 10.0, 14.0, 18.0), (0.01, 0.05), (1, 2, 5, 10)
SOURCES = ("other sites", "random simulation")
STEPS = (0.03, 0.1, 0.3, 1.0, 3.0)


def controllers(delay, forecaster):
    a, b = SETTINGS["priced"]
    out = {
        "fixed 2 dB margin": Margin(2.0),
        "limit per slot": Limited(),
        "outer loop": Margin(1.0, SETTINGS["outer loop"][str(delay)]),
        "eased outer loop": Margin(1.0, SETTINGS["eased outer loop"][str(delay)], ease=True),
        "scaled margin": Margin(1.5, SETTINGS["scaled margin"][str(delay)], "s"),
        "price only": Priced(a, 0.0),
        "priced": Priced(a, b),
    }
    if forecaster == "linear":  # step sizes, for the sensitivity check
        out |= {f"outer loop {s}": Margin(1.0, s) for s in STEPS}
        out |= {f"eased outer loop {s}": Margin(1.0, s, ease=True) for s in STEPS}
        out |= {f"priced {x} {y}": Priced(x, y) for x, y in ((a / 3, b), (a * 3, b), (a, b / 3), (a, b * 3))}
    return out


def fit_and_test(source, site, links, delay, forecaster, seed):
    """One trained forecaster, tested on every record of one site (or of all sites)."""
    fit, tune = data.examples(source, links[0], delay, seed)
    model = FORECASTERS[forecaster](delay, seed).fit(fit, tune)
    snr, limit = (v.ravel() for v in np.meshgrid(SNRS, LIMITS))
    rows = []
    for link in links:
        X, future = data.windows(data.split(data.load()[link])[2], delay)
        forecast, table = model.predict(X), loss_table(future, snr)
        for name, c in controllers(delay, forecaster).items():
            modes, losses, _ = run(c, forecast, table, delay, snr, limit)
            sent = (modes[:len(modes) - delay] >= 0).sum(0)
            for b, score in enumerate(scores(modes, losses, table)):
                ceiling = limit[b] * (1 + c.price[b] / (c.price_step * max(sent[b], 1))) if isinstance(c, Priced) else ""
                rows.append({"link": link, "source": source, "delay": delay, "forecaster": forecaster, "seed": seed,
                             "controller": name, "snr": snr[b], "limit": limit[b], "slots": len(X), **score, "ceiling": ceiling})
    return rows


def cached(*job):
    """Keep the result of each finished job, so an interrupted run can go on."""
    file = OUT / "parts" / ("_".join(str(j) for k, j in enumerate(job) if k != 2).replace(" ", "-") + ".json")
    if not file.exists():
        rows = [{k: v.item() if isinstance(v, np.generic) else v for k, v in r.items()} for r in fit_and_test(*job)]
        file.parent.mkdir(parents=True, exist_ok=True)
        file.with_suffix(".tmp").write_text(json.dumps(rows))
        file.with_suffix(".tmp").rename(file)
    return json.loads(file.read_text())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--jobs", type=int, default=2, help="processes at the same time")
    p.add_argument("--seeds", type=int, default=3, help="training runs of the neural forecaster")
    args = p.parse_args()
    if args.quick:
        jobs = [("other sites", k, 2, "linear", 0) for k in ("chamber fan", "500 m day")]
        jobs = [(s, data.SITES[k], [k], d, f, r) for s, k, d, f, r in jobs]
    else:
        sites = {s: [k for k in data.LINKS if data.SITES[k] == s] for s in dict.fromkeys(data.SITES.values())}
        groups = [("other sites", s, ks) for s, ks in sites.items()]
        groups += [("random simulation", "all", list(data.LINKS))]
        jobs = [(*g, d, "neural", r) for g in groups for d in DELAYS for r in range(args.seeds)]
        jobs += [(*g, d, "linear", 0) for g in groups for d in DELAYS]
    start = time.time()
    rows = sum(Parallel(n_jobs=args.jobs, verbose=5)(delayed(fit_and_test if args.quick else cached)(*j) for j in jobs), [])
    out = OUT / ("quick.csv" if args.quick else "all_runs.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in r.items()} for r in rows)
    print(f"{len(rows)} rows in {out} after {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
