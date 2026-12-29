"""Turn results/all_runs.csv into results/cases.csv and results/summary.md.

A case is one record, training source, delay, SNR and limit. Training runs with
different seeds are averaged first.
"""
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

from riskamc.data import LINKS

OUT = Path(__file__).parent / "results"
KEY = ("link", "source", "delay", "snr", "limit")
SCORES = ("loss", "goodput", "of_ideal", "paused", "bad_seconds", "ceiling")
MAIN = ("fixed 2 dB margin", "limit per slot", "outer loop", "eased outer loop", "scaled margin", "price only", "priced")


def cases(file=OUT / "all_runs.csv"):
    """{(forecaster, controller): {case: scores}} averaged over seeds."""
    runs = defaultdict(list)
    with open(file) as f:
        for r in csv.DictReader(f):
            case = (r["link"], r["source"], int(r["delay"]), float(r["snr"]), float(r["limit"]))
            runs[r["forecaster"], r["controller"], case].append([float(r[k] or "nan") for k in SCORES])
    out = defaultdict(dict)
    for (f, c, case), v in runs.items():
        out[f, c][case] = dict(zip(SCORES, np.mean(v, 0)))
    best = {}
    steps = [v for (f, c), v in out.items() if f == "linear" and "outer loop " in c]
    for case in steps[0]:  # knows the best kind and step of the outer loop for every single case
        kept = [v[case] for v in steps if v[case]["loss"] <= 1.1 * case[-1]]
        best[case] = max(kept, key=lambda r: r["of_ideal"]) if kept else min((v[case] for v in steps), key=lambda r: r["loss"])
    out["linear", "best outer loop in hindsight"] = best
    return out


def table(results, forecaster, limit, controllers):
    lines = ["| Controller | Loss, lowest to highest case | Cases within the limit | Goodput, % of ideal | Worst case | Paused | Bad seconds |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for c in controllers:
        rows = [r for k, r in results[forecaster, c].items() if k[-1] == limit]
        loss, good = (np.array([r[k] for r in rows]) for k in ("loss", "of_ideal"))
        lines.append(f"| {c} | {100 * loss.min():.2f}% to {100 * loss.max():.2f}% | {np.mean(loss <= 1.1 * limit):.0%} | "
                     f"{100 * good.mean():.1f} | {100 * good.min():.1f} | {100 * np.mean([r['paused'] for r in rows]):.1f}% | "
                     f"{100 * np.mean([r['bad_seconds'] for r in rows]):.2f}% |")
    return "\n".join(lines)


def main():
    results = cases()
    with open(OUT / "cases.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(("forecaster", "controller", *KEY, *SCORES))
        for (fc, c), rows in results.items():
            w.writerows((fc, c, *case, *(f"{r[k]:.6g}" for k in SCORES)) for case, r in rows.items())
    n = len(results["linear", "priced"]) // 2
    text = [f"# Results\n\nEach table covers {n} cases: {len(LINKS)} records, 2 training sources, 4 delays and 4 average SNRs. "
            "\"Within the limit\" allows 10% above it, because the limit concerns a long average. "
            "A bad second loses more than 20% of what it sent. The ideal knows every coming slot.\n"]
    for forecaster in ("linear", "neural"):
        for limit in (0.05, 0.01):
            extra = ("best outer loop in hindsight",) if forecaster == "linear" else ()
            text.append(f"## {forecaster.capitalize()} forecaster, loss limit {limit:.0%}\n\n{table(results, forecaster, limit, MAIN + extra)}\n")
    (OUT / "summary.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
