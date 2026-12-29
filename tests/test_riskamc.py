import numpy as np
import pytest

from riskamc import data
from riskamc.control import PAUSE, Limited, Margin, Priced, loss_table, run, scores
from riskamc.forecast import Forecast, Linear, Neural, inputs
from riskamc.modes import NAMES, RATE, SNR, TABLE


def link(n=3000, seed=0, claim=1.0):
    """A random-walk-like link with a forecast whose spread is `claim` times the true one."""
    rng = np.random.default_rng(seed)
    centre = 4 * np.sin(np.arange(n) / 90)
    future = centre[:, None] + rng.logistic(0, 0.8, (n, 1)) + rng.normal(0, 0.2, (n, data.FINE))
    forecast = Forecast(centre, np.full(n, 0.8 * claim), lambda i, z: 1 / (1 + np.exp(-z)))
    return future, forecast


SNRS, LIMITS = np.array([8.0, 14.0, 8.0, 14.0]), np.array([0.01, 0.01, 0.05, 0.05])


def play(controller, delay=3, **kw):
    future, f = link(**kw)
    table = loss_table(future, SNRS)
    return (*run(controller, f, table, delay, SNRS, LIMITS), table)


def test_modes_are_ordered_and_none_is_dominated():
    assert len(TABLE) == 28 and len(NAMES) == len(set(NAMES))
    assert (np.diff(SNR) > 0).all() and (np.diff(RATE) > 0).all()
    for _, snr, rate in TABLE:
        assert RATE[SNR <= snr].max() >= rate


def test_loss_is_the_share_of_the_slot_below_the_need():
    future = np.array([[0.0, 0.0, -20.0, -20.0]])
    t = loss_table(future, np.array([SNR[3]]))[0, 0]
    assert t[:4].tolist() == [0.5] * 4 and (t[4:] == 1).all()


@pytest.mark.parametrize("delay", [1, 4])
def test_window_ends_delay_slots_before_the_future(delay):
    slots = np.arange(200.0)[:, None].repeat(data.FINE, 1) / 100
    X, future = data.windows(slots, delay)
    assert np.allclose(future[:, 0] - X[:, -1], delay / 100, atol=1e-6)


def test_windows_skip_missing_slots():
    slots = np.zeros((100, data.FINE))
    slots[60] = np.nan
    X, future = data.windows(slots, 2)
    assert np.isfinite(X).all() and np.isfinite(future).all()
    assert len(X) == 100 - data.HISTORY + 1 - 2 - 2  # slot 60 as the latest report, and as the future


def test_parts_are_in_time_order_and_do_not_overlap():
    a, b, c = data.split(np.arange(1000))
    assert a[-1] < b[0] and b[-1] < c[0] and len(a) + len(b) + len(c) == 1000


def test_target_site_is_never_used_for_training(monkeypatch):
    seen = []
    records = {k: np.full((2000, data.FINE), float(i)) + np.random.default_rng(i).normal(0, 0.1, (2000, data.FINE))
               for i, k in enumerate(data.LINKS)}
    monkeypatch.setattr(data, "load", lambda: records)
    X, _ = data.examples("other sites", "42 m", 2)[0]
    seen = set(np.round(X[:, -1]).astype(int))
    assert seen == {i for i, k in enumerate(data.LINKS) if data.SITES[k] != data.SITES["42 m"]}


def test_controller_cannot_see_the_future():
    """Changing everything after slot 1000 must not change any choice up to slot 1000 + delay."""
    future, f = link()
    other = future.copy()
    other[1000:] -= 30
    for make in (lambda: Priced(), lambda: Margin(1, 0.3)):
        a, b = (run(make(), f, loss_table(x, SNRS), 3, SNRS, LIMITS)[0] for x in (future, other))
        assert (a[:1003] == b[:1003]).all() and (a[1003:] != b[1003:]).any()


@pytest.mark.parametrize("claim", [0.2, 1.0, 3.0])
@pytest.mark.parametrize("delay", [1, 10])
def test_ceiling_holds_exactly(claim, delay):
    """Mean loss of the sent slots <= limit * (1 + final price / (step * sent slots))."""
    c = Priced(0.1, 0.03)
    modes, losses, prices, _ = play(c, delay, claim=claim)
    known = slice(0, len(modes) - delay)
    sent = (modes[known] >= 0).sum(0)
    mean = losses[known].sum(0) / sent
    assert (mean <= LIMITS * (1 + c.price / (0.1 * sent)) + 1e-9).all()


@pytest.mark.parametrize("claim", [0.3, 1.0])
def test_price_stays_under_the_square_root_bound(claim):
    """Bound on the price from the report (Eq. 10), with the measured honesty term."""
    a, delay = 0.1, 5
    c = Priced(a, 0.03)
    expected = []
    learn = c.learn
    c.learn = lambda i, m, l, low: (expected.append(c.expected[i].copy()), learn(i, m, l, low))
    modes, losses, prices, _ = play(c, delay, claim=claim)
    n = len(modes) - delay
    sent, p = modes[:n] >= 0, np.array(expected)
    honesty = (prices[:n] * (losses[:n] - p) * sent).sum(0)
    g = a * (1 / LIMITS)
    bound = np.sqrt(np.maximum(n * (1 + 2 * delay) * g ** 2 + 2 * g * (n * RATE[-1] + honesty), 0))
    assert (c.price <= bound).all()


def test_honesty_loop_repairs_an_overconfident_forecast():
    with_loop = scores(*(lambda r: (r[0], r[1], r[3]))(play(Priced(0.1, 0.03), claim=0.2, n=12000)))
    without = scores(*(lambda r: (r[0], r[1], r[3]))(play(Priced(0.1, 0.0), claim=0.2, n=12000)))
    assert sum(a["loss"] for a in with_loop) < sum(b["loss"] for b in without)


def test_limit_is_a_ceiling_on_a_calm_link():
    """With almost no fading the outer loop spends the whole allowance, the priced controller does not."""
    rng = np.random.default_rng(1)
    future = rng.normal(0, 0.02, (6000, data.FINE))
    f = Forecast(np.zeros(6000), np.full(6000, 0.02), lambda i, z: 1 / (1 + np.exp(-np.clip(1.7 * z, -500, 500))))
    table = loss_table(future, SNRS)
    outer, priced = (scores(*run(c, f, table, 2, SNRS, LIMITS)[:2], table) for c in (Margin(1, 0.3), Priced()))
    assert outer[3]["loss"] > 0.045 and priced[3]["loss"] < 0.005
    assert priced[3]["goodput"] > outer[3]["goodput"]


def test_eased_outer_loop_comes_back_after_a_fade():
    """The usual loop can raise its margin so far that it never sends again. The eased one returns."""
    future = np.zeros((4000, data.FINE))
    future[200:400] = -30
    f = Forecast(np.zeros(4000), np.ones(4000), None)  # a forecast that misses the fade
    table = loss_table(future, SNRS)
    usual, eased = (run(Margin(1, 0.3, ease=e), f, table, 3, SNRS, LIMITS)[0] for e in (False, True))
    assert (usual[-500:] == PAUSE).all() and (eased[-500:, 2:] >= 0).all()


def test_per_slot_limit_and_pause():
    modes, losses, _, table = play(Limited())
    assert set(np.unique(modes)) <= set(range(PAUSE, len(RATE)))
    assert (losses[modes == PAUSE] == 0).all()


def test_ideal_is_an_upper_limit():
    for c in (Priced(), Margin(1, 0.3), Limited()):
        modes, losses, _, table = play(c)
        assert all(0 <= s["of_ideal"] <= 1 for s in scores(modes, losses, table))


def test_inputs_do_not_depend_on_power_level_or_unit():
    X = np.random.default_rng(0).normal(0, 2, (50, data.HISTORY))
    F, s = inputs(X, 2)
    G, t = inputs(3 * X + 7, 2)
    assert np.allclose(F, G, rtol=0.02, atol=0.02) and np.allclose(t, 3 * s, rtol=0.02)


def test_linear_forecast_is_a_probability_and_calibrated():
    rng = np.random.default_rng(3)
    fit, tune, test = (data.random_simulation(2, rng, links=8, seconds=30) for _ in range(3))
    f = Linear(2).fit(fit, tune).predict(test[0])
    p = np.array([f.below(i, np.linspace(-9, 9, 40)) for i in range(0, len(test[0]), 50)])
    assert (np.diff(p, axis=1) >= 0).all() and 0 < p.min() and p.max() < 1
    z = (test[1] - f.centre[:, None]) / f.s[:, None]
    for level in (-1.0, 0.0, 1.0):
        assert abs((z < level).mean() - f.below(0, level)) < 0.06


def test_neural_forecaster_learns_and_is_repeatable():
    pytest.importorskip("torch")
    rng = np.random.default_rng(4)
    fit, tune = (data.random_simulation(2, rng, links=4, seconds=20) for _ in range(2))
    a, b = (Neural(2, seed=1, hidden=16, epochs=3).fit(fit, tune) for _ in range(2))
    assert a.history == b.history and a.history[-1][0] < a.history[0][0]
    f = a.predict(tune[0])
    p = np.array([f.below(i, np.linspace(-30, 30, 20)) for i in range(5)])
    assert (np.diff(p, axis=1) >= 0).all() and 0 < p.min() and p.max() < 1
