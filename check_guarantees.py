"""Measure both propositions of the report on the recorded links.

Delay 100 ms, linear forecaster learned from random simulated links.
"""
import csv
from pathlib import Path

import numpy as np

from riskamc import data
from riskamc.control import Priced, loss_table, run
from riskamc.forecast import Linear
from riskamc.modes import RATE
from run_experiments import LIMITS, SETTINGS, SNRS

OUT = Path(__file__).parent / "results/guarantees.csv"
DELAY = 5


class Recorder(Priced):
    """Also stores the promised loss of every slot."""

    def begin(self, f, snr, limit):
        super().begin(f, snr, limit)
        self.promised = []

    def learn(self, i, mode, loss, lowest_loss):
        self.promised.append(self.expected[i])
        super().learn(i, mode, loss, lowest_loss)


def main():
    a, b = SETTINGS["priced"]
    snr, limit = (v.ravel() for v in np.meshgrid(SNRS, LIMITS))
    model = Linear(DELAY).fit(*data.examples("random simulation", None, DELAY))
    rows = []
    for link in data.LINKS:
        X, future = data.windows(data.split(data.load()[link])[2], DELAY)
        c = Recorder(a, b)
        modes, losses, prices = run(c, model.predict(X), loss_table(future, snr), DELAY, snr, limit)
        n = len(modes) - DELAY  # slots whose feedback has arrived
        sent, losses, prices, promised = modes[:n] >= 0, losses[:n], prices[:n], np.array(c.promised)
        count, g = sent.sum(0), a / limit
        H = (prices * (losses - promised) * sent).sum(0)
        highest = np.sqrt(np.maximum(n * (1 + 2 * DELAY) * g ** 2 + 2 * g * (n * RATE[-1] + H), 0))
        out = {"loss": losses.sum(0) / count, "final_price": c.price, "ceiling_prop1": limit * (1 + c.price / (a * count)),
               "price_bound_prop2": highest, "ceiling_prop2": limit * (1 + highest / (a * count)),
               "H_over_N_Rmax": H / (n * RATE[-1]), "share_price_zero": (prices == 0).mean(0)}
        assert (out["loss"] <= out["ceiling_prop1"] + 1e-9).all() and (c.price <= highest + 1e-9).all()
        rows += [{"link": link, "snr": snr[k], "limit": limit[k], **{m: f"{v[k]:.5g}" for m, v in out.items()}} for k in range(len(snr))]
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows(rows)
    print(f"Both guarantees hold in all {len(rows)} cases, details in {OUT}")


if __name__ == "__main__":
    main()
