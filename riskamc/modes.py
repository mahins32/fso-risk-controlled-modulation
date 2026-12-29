"""Modulation and coding modes of the DVB-S2 standard.

Required SNR (Es/N0, dB) and spectral efficiency (bit/s/Hz) for normal frames
over a clean channel, from ETSI EN 302 307, Table 13.
"""
import numpy as np

TABLE = [
    ("QPSK 1/4", -2.35, 0.490243), ("QPSK 1/3", -1.24, 0.656448), ("QPSK 2/5", -0.30, 0.789412),
    ("QPSK 1/2", 1.00, 0.988858), ("QPSK 3/5", 2.23, 1.188304), ("QPSK 2/3", 3.10, 1.322253),
    ("QPSK 3/4", 4.03, 1.487473), ("QPSK 4/5", 4.68, 1.587196), ("QPSK 5/6", 5.18, 1.654663),
    ("8PSK 3/5", 5.50, 1.779991), ("QPSK 8/9", 6.20, 1.766451), ("QPSK 9/10", 6.42, 1.788612),
    ("8PSK 2/3", 6.62, 1.980636), ("8PSK 3/4", 7.91, 2.228124), ("16APSK 2/3", 8.97, 2.637201),
    ("8PSK 5/6", 9.35, 2.478562), ("16APSK 3/4", 10.21, 2.966728), ("8PSK 8/9", 10.69, 2.646012),
    ("8PSK 9/10", 10.98, 2.679207), ("16APSK 4/5", 11.03, 3.165623), ("16APSK 5/6", 11.61, 3.300184),
    ("32APSK 3/4", 12.73, 3.703295), ("16APSK 8/9", 12.89, 3.523143), ("16APSK 9/10", 13.13, 3.567342),
    ("32APSK 4/5", 13.64, 3.951571), ("32APSK 5/6", 14.28, 4.119540), ("32APSK 8/9", 15.69, 4.397854),
    ("32APSK 9/10", 16.05, 4.453027)]

# Keep a mode only if no other mode is faster at the same or a lower SNR.
_best, USED = 0.0, []
for _row in sorted(TABLE, key=lambda r: r[1]):
    if _row[2] > _best:
        USED.append(_row)
        _best = _row[2]
NAMES = [r[0] for r in USED]
SNR = np.array([r[1] for r in USED])
RATE = np.array([r[2] for r in USED])
