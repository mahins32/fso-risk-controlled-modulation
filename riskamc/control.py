"""Choose a mode for every slot. Several settings run side by side as one batch.

A setting is a pair (average SNR, loss limit). Losses are the share of a slot
during which the SNR was below what the chosen mode needs. The transmitter
hears the loss of a slot `delay` slots after it sent it.
"""
import numpy as np

from .modes import RATE, SNR

PAUSE = -1


class Margin:
    """Highest mode that fits under the forecast minus a margin.

    unit "dB" with a step is the outer loop used in 5G. unit "s" scales the
    margin with the recent variability of the signal. The margin stands still
    while the link pauses, unless `ease` is set: then a pause counts as a slot
    without loss, and the link comes back sooner.
    """

    def __init__(self, start, step=0.0, unit="dB", ease=False):
        self.start, self.step, self.unit, self.ease = start, step, unit, ease

    def begin(self, f, snr, limit):
        self.f, self.snr, self.limit = f, snr, limit
        self.k = np.broadcast_to(np.asarray(self.start, float), snr.shape).copy()

    def choose(self, i):
        unit = self.f.s[i] if self.unit == "s" else 1.0
        floor = self.f.centre[i] + self.snr - self.k * unit
        return np.searchsorted(SNR, floor, side="right") - 1

    def learn(self, i, mode, loss, lowest_loss):
        self.k += self.step * np.where(mode >= 0, loss - self.limit, -self.limit if self.ease else 0)


class Limited:
    """Fastest mode whose forecast loss is within the limit, slot by slot. No feedback."""

    def begin(self, f, snr, limit):
        self.f, self.snr, self.limit = f, snr, limit

    def choose(self, i):
        p = self.f.below(i, (SNR - self.snr[:, None] - self.f.centre[i]) / self.f.s[i])
        value = np.where(p <= self.limit[:, None], RATE * (1 - p), 0)
        return np.where(value.max(1) > 0, value.argmax(1), PAUSE)

    def learn(self, i, mode, loss, lowest_loss):
        pass


class Priced:
    """Pay a price for risk, and keep the risk forecast honest.

    The mode with the largest  rate * (1 - p) - price * (p - limit)  is sent,
    where p is the forecast loss. If even the best is not above zero, the link pauses.
    price: rises after losses above the limit, falls otherwise, never below zero
    shift: moves the forecast down when more is lost than it predicted
    """

    def __init__(self, price_step=0.1, shift_step=0.1):
        self.price_step, self.shift_step = price_step, shift_step

    def begin(self, f, snr, limit):
        self.f, self.snr, self.limit = f, snr, limit
        self.price, self.shift = np.zeros(len(snr)), np.zeros(len(snr))
        self.expected = {}

    def choose(self, i):
        z = (SNR - self.snr[:, None] - self.f.centre[i]) / self.f.s[i]
        p = self.f.below(i, z + self.shift[:, None])
        value = RATE * (1 - p) - self.price[:, None] * (p - self.limit[:, None])
        best = value.argmax(1)
        rows = np.arange(len(best))
        mode = np.where(value[rows, best] > 0, best, PAUSE)
        self.expected[i] = p[rows, np.maximum(mode, 0)]  # while pausing: the most robust mode
        return mode

    def learn(self, i, mode, loss, lowest_loss):
        sent = mode >= 0
        self.price = np.maximum(0, self.price + self.price_step * np.where(sent, loss / self.limit - 1, 0))
        # While pausing, the channel report still tells whether the most robust mode would have failed.
        seen = np.where(sent, loss, lowest_loss)
        self.shift += self.shift_step * (seen - self.expected.pop(i))


def loss_table(future, snr):
    """Share of each slot below the need of each mode: [slot, setting, mode]."""
    out = np.empty((len(future), len(snr), len(SNR)), np.float32)
    for b, level in enumerate(snr):
        for j, need in enumerate(SNR):
            out[:, b, j] = (future < need - level).mean(1)
    return out


def run(controller, forecast, table, delay, snr, limit):
    """Returns mode, loss and price for every slot and setting."""
    n, b = table.shape[:2]
    rows = np.arange(b)
    modes, losses, prices = np.full((n, b), PAUSE), np.zeros((n, b)), np.zeros((n, b))
    controller.begin(forecast, snr, limit)
    for i in range(n):
        if i >= delay:
            k = i - delay
            controller.learn(k, modes[k], losses[k], table[k, :, 0])
        mode = controller.choose(i)
        modes[i] = mode
        losses[i] = np.where(mode >= 0, table[i, rows, np.maximum(mode, 0)], 0)
        prices[i] = getattr(controller, "price", 0)
    return modes, losses, prices


def scores(modes, losses, table):
    """One dict per setting."""
    sent = modes >= 0
    ideal = (RATE * (1 - table)).max(2).mean(0)  # knows every coming slot
    good = np.where(sent, RATE[np.maximum(modes, 0)] * (1 - losses), 0).mean(0)
    out = []
    for b in range(modes.shape[1]):
        n = len(modes) // 50 * 50
        s, l = sent[:n, b].reshape(-1, 50).sum(1), losses[:n, b].reshape(-1, 50).sum(1)
        out.append({"loss": losses[:, b].sum() / max(sent[:, b].sum(), 1), "goodput": good[b],
                    "of_ideal": good[b] / ideal[b], "paused": 1 - sent[:, b].mean(),
                    "bad_seconds": np.mean(l > 0.2 * np.maximum(s, 1))})
    return out
