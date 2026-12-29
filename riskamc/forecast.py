"""Forecast how likely each power level is in a coming slot.

Both forecasters work in units of the recent variability `s` of the signal, so
that what they learn can move from one link to another.
"""
import numpy as np
from sklearn.linear_model import Ridge

GRID = np.linspace(-40, 40, 4001)


def variability(X, delay):
    """Typical change over one delay, taken from the window itself."""
    d = X[:, delay:] - X[:, :-delay]
    return np.sqrt(np.mean(d ** 2, axis=1)) + 0.01  # 0.01 dB keeps it above zero


def inputs(X, delay):
    s = variability(X, delay)
    return (X[:, :-1] - X[:, -1:]) / s[:, None], s


class Forecast:
    """centre: expected power in dB. s: its unit. below(i, z): probability of ending under centre + z*s."""

    def __init__(self, centre, s, below):
        self.centre, self.s, self._below = centre, s, below

    def below(self, i, z):
        # 1% of the weight sits on a heavy tail: no forecast may claim zero risk.
        return 0.99 * self._below(i, z) + 0.01 * (0.5 + np.arctan(z) / np.pi)


class Linear:
    """Ridge regression for the centre, observed errors for the spread around it."""

    def __init__(self, delay, seed=0):
        self.delay, self.model = delay, Ridge(1.0)

    def fit(self, fit, tune):
        (X, future), (Xt, ft) = fit, tune
        F, s = inputs(X, self.delay)
        self.model.fit(F, (future.mean(1) - X[:, -1]) / s)
        F, s = inputs(Xt, self.delay)
        errors = (ft - (Xt[:, -1] + s * self.model.predict(F))[:, None]) / s[:, None]
        self.table = np.searchsorted(np.sort(errors.ravel()), GRID) / errors.size
        return self

    def predict(self, X):
        F, s = inputs(X, self.delay)
        return Forecast(X[:, -1] + s * self.model.predict(F), s, lambda i, z: np.interp(z, GRID, self.table))


class Neural:
    """Gated recurrent network that outputs a mixture of three logistic distributions."""

    def __init__(self, delay, seed=0, hidden=48, epochs=8, examples=30000, device=None):
        self.examples = examples
        self.delay, self.seed, self.hidden, self.epochs, self.device = delay, seed, hidden, epochs, device

    def _tensors(self, X):
        F, s = inputs(X, self.delay)
        steps = np.concatenate([F, np.zeros((len(F), 1))], 1)
        return self.torch.tensor(steps, dtype=self.torch.float32, device=self.device).clamp(-20, 20), s

    def _heads(self, T):
        out, _ = self.net["gru"](T.unsqueeze(-1))
        w, m, log_b = self.net["head"](out[:, -1]).chunk(3, dim=1)
        return w.log_softmax(1), m, log_b.clamp(-5, 4)

    def _loss(self, T, target):
        w, m, log_b = (v.unsqueeze(1) for v in self._heads(T))
        z = (target.unsqueeze(2) - m) / log_b.exp()
        density = w - z - log_b - 2 * self.torch.nn.functional.softplus(-z)
        return -density.logsumexp(2).mean()

    def fit(self, fit, tune):
        import torch
        self.torch = torch
        torch.manual_seed(self.seed)
        self.device = self.device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.net = torch.nn.ModuleDict({
            "gru": torch.nn.GRU(1, self.hidden, batch_first=True),
            "head": torch.nn.Sequential(torch.nn.Linear(self.hidden, 48), torch.nn.GELU(), torch.nn.Linear(48, 9)),
        }).to(self.device)

        pick = np.random.default_rng(self.seed)
        # Neighbouring windows are nearly the same, so a random part of them is enough.
        fit, tune = ([v[k] for v in part] for part in (fit, tune)
                     for k in [pick.permutation(len(part[0]))[:self.examples]])

        def pack(X, future):
            T, s = self._tensors(X)
            y = (future[:, ::4] - X[:, -1:]) / s[:, None]  # five samples per slot are enough to learn from
            return T, torch.tensor(y, dtype=torch.float32, device=self.device).clamp(-200, 200)
        (T, y), (Tt, yt) = pack(*fit), pack(*tune)
        batches = len(T) // 512
        opt = torch.optim.AdamW(self.net.parameters(), lr=3e-3, weight_decay=1e-4)
        plan = torch.optim.lr_scheduler.OneCycleLR(opt, 3e-3, total_steps=self.epochs * batches)
        best, self.history = np.inf, []
        for _ in range(self.epochs):
            self.net.train()
            total = 0.0
            for batch in torch.randperm(len(T), device=self.device)[:batches * 512].view(batches, 512):
                loss = self._loss(T[batch], y[batch])
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.net.parameters(), 1.0)
                opt.step()
                plan.step()
                total += loss.item()
            self.net.eval()
            with torch.no_grad():
                held_out = np.mean([self._loss(a, b).item() for a, b in zip(Tt.split(8192), yt.split(8192))])
            self.history.append((total / batches, float(held_out)))
            if held_out < best:  # keep the epoch that does best on held-out data
                best, keep = held_out, {k: v.clone() for k, v in self.net.state_dict().items()}
        self.net.load_state_dict(keep)
        return self

    def predict(self, X):
        T, s = self._tensors(X)
        with self.torch.no_grad():
            parts = [self._heads(t) for t in T.split(8192)]
        w, m, log_b = (self.torch.cat([p[k] for p in parts]).double().cpu().numpy() for k in range(3))
        w = np.exp(w)
        middle = (w * m).sum(1)
        offset, inverse = m - middle[:, None], np.exp(-log_b)

        def below(i, z):
            a = (np.asarray(z)[..., None] - offset[i]) * inverse[i]
            return (w[i] / (1 + np.exp(-np.clip(a, -500, 500)))).sum(-1)
        return Forecast(X[:, -1] + s * middle, s, below)


FORECASTERS = {"linear": Linear, "neural": Neural}
