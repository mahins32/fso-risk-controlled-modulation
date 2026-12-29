"""Measured and simulated links, cut into 20 ms slots with the detail inside each slot."""
from functools import lru_cache
from pathlib import Path

import numpy as np

from .channel import random_link, simulate

SLOT = 0.02     # seconds between two decisions
HISTORY = 32    # past slots the forecaster sees (0.64 s)
FINE = 20       # samples kept per slot (1 ms each); the 500 m records have only 2
FILE = Path(__file__).parents[1] / "data/links_fine.npz"
SITES = {"42 m": "Aveiro outdoor", "500 m night": "Athens campus", "500 m day": "Athens campus",
         "chamber fan": "Aveiro chamber", "chamber heat": "Aveiro chamber",
         "chamber mixed A": "Aveiro chamber", "chamber mixed B": "Aveiro chamber"}
LINKS = tuple(SITES)


@lru_cache
def load():
    """{name: power in dB relative to the mean, one row per slot, NaN where nothing was recorded}"""
    out = {}
    with np.load(FILE) as z:
        for name in LINKS:
            v = z[name].astype(np.float32)
            v[v < -32000] = np.nan
            per_slot = 2 if name.startswith("500 m") else FINE
            out[name] = v[:len(v) // per_slot * per_slot].reshape(-1, per_slot) / 100
    return out


def split(slots, fit=0.45, tune=0.15):
    """Chronological parts: fit the forecaster, calibrate it, test."""
    a, b = int(len(slots) * fit), int(len(slots) * (fit + tune))
    return slots[:a], slots[a:b], slots[b:]


def slot_power(slots):
    """Mean power of each slot in dB. This is what the receiver reports."""
    ok = np.isfinite(slots)
    total = np.where(ok, 10 ** (slots / 10), 0).sum(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(ok.any(1), 10 * np.log10(total / ok.sum(1)), np.nan)


def windows(slots, delay):
    """X: the last reported powers. future: the samples inside the slot `delay` steps later.

    Gaps in X are filled with the previous value. Cases whose latest report or
    future slot is missing are dropped.
    """
    x = slot_power(slots)
    ok = np.isfinite(x)
    last = np.maximum.accumulate(np.where(ok, np.arange(len(x)), 0))
    w = np.lib.stride_tricks.sliding_window_view(x[last], HISTORY)[:-delay]
    now = np.arange(HISTORY - 1, len(x) - delay)
    keep = ok[now] & ok[now + delay] & np.isfinite(w[:, 0])
    future = slots[now[keep] + delay]
    gap = np.isnan(future)  # one of the two samples can be missing at 500 m
    return w[keep].astype(float), np.where(gap, np.nanmax(future, axis=1, keepdims=True), future)


def spread(future, n=FINE):
    """The same number of samples per slot for every record."""
    return np.repeat(future, n // future.shape[1], axis=1)


def join(parts):
    return tuple(np.concatenate(p) for p in zip(*parts))


def random_simulation(delay, rng, links=40, seconds=60):
    """Slots from many random links. Nothing about the target is used."""
    out = []
    for _ in range(links):
        link = random_link(rng)
        db = 10 * np.log10(simulate(link.rytov, link.tau, seconds, rng=rng))
        out.append(windows(db.reshape(-1, FINE), delay))
    return join(out)


def examples(source, target, delay, seed=0):
    """(fit, tune) examples from simulation or from every record of the other sites."""
    if source == "random simulation":
        return tuple(random_simulation(delay, np.random.default_rng([seed, i])) for i in (0, 1))
    parts = [split(v)[:2] for k, v in load().items() if SITES[k] != SITES[target]]
    out = []
    for part in zip(*parts):
        sets = [windows(p, delay) for p in part]
        n = min(len(X) for X, _ in sets)  # each record counts equally
        out.append(join([(X[-n:], spread(f[-n:])) for X, f in sets]))
    return tuple(out)
