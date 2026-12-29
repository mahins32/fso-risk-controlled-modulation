"""Rebuild data/links_fine.npz from the original Zenodo files (about 140 MB).

You do not need this to run the experiments: the result is already included.
Unpack the archives listed in data/README.md into one folder, then run:
    python prepare_data.py FOLDER
"""
import sys
from pathlib import Path

import numpy as np
from scipy.io import loadmat

OUT = Path(__file__).parent / "data/links_fine.npz"
CHAMBER = {"chamber fan": "17_11_only_fan_mono", "chamber heat": "17_11_only_heaters_mono",
           "chamber mixed A": "17_11_heaters_fan_mono", "chamber mixed B": "17_11_heaters_fan_mono_41d"}


def average_in_bins(t, power, step):
    """Mean linear power per time bin. Empty bins become NaN."""
    k = np.floor((np.asarray(t) - t[0]) / step + 1e-9).astype(int)
    with np.errstate(invalid="ignore"):
        return np.bincount(k, power) / np.bincount(k)


def chamber_dbm(path):
    """Detector counts to dBm, with the calibration in the authors' dataAnalyses_VA.m."""
    with open(path, encoding="latin1") as f:
        counts = [float(line.split(",")[0]) for line in f if line[0].isdigit()]
    return 0.0178 * np.array(counts) - 58.9417


def main(folder):
    def find(name):
        return next(p for p in Path(folder).rglob(name) if "channel estimation" not in str(p))
    fast = {"42 m": loadmat(find("FSO_14September_22H.mat"))["power_14S22"].ravel()}
    fast |= {name: chamber_dbm(find(file)) for name, file in CHAMBER.items()}
    # 10 kHz records in 1 ms bins, 100 Hz records in 10 ms bins
    out = {k: average_in_bins(np.arange(len(v)) / 10_000, 10 ** (v / 10), 0.001) for k, v in fast.items()}
    out |= {f"500 m {t.lower()}": average_in_bins(*np.genfromtxt(find(f"{t}_500m.txt"), skip_header=1).T, 0.01)
            for t in ("Night", "Day")}
    packed = {}
    for k, v in out.items():
        db = 10 * np.log10(v / np.nanmean(v))
        packed[k] = np.where(np.isfinite(db), np.round(100 * db), -32768).astype(np.int16)  # 0.01 dB steps
        print(f"{k}: {len(v)} samples, {np.isnan(v).mean():.1%} empty, lowest {np.nanmin(db):.1f} dB")
    np.savez_compressed(OUT, **packed)


if __name__ == "__main__":
    main(sys.argv[1])
