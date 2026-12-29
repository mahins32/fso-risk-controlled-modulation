"""Draw the README and report figures from results/ and data/."""
from pathlib import Path

import matplotlib
import matplotlib.ticker
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from riskamc import data
from riskamc.control import Margin, Priced, loss_table, run
from riskamc.forecast import Linear
from riskamc.modes import SNR
from run_experiments import DELAYS, SETTINGS, STEPS
from summarize import cases

ROOT = Path(__file__).parent
INK, GRID, TEAL, RED = "#1a1a1a", "#e3e3e3", "#1b8a6b", "#c23030"
LOOK = {"fixed 2 dB margin": ("#8c8c8c", "X", "Fixed 2 dB margin"), "limit per slot": ("#a0762a", "v", "Limit per slot"),
        "outer loop": ("#2f6db3", "s", "Outer loop (5G style)"), "eased outer loop": ("#1b8a6b", "D", "Eased outer loop"),
        "scaled margin": ("#6d4c41", "P", "Scaled margin"), "price only": ("#6b4fb8", "^", "Price loop only"),
        "priced": ("#d9601a", "o", "Price and honesty loops")}
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "mathtext.fontset": "stix", "font.size": 9, "axes.titlesize": 9.5, "text.color": INK,
                     "axes.edgecolor": "#8a8a8a", "axes.linewidth": 0.6, "xtick.major.width": 0.6,
                     "ytick.major.width": 0.6, "xtick.direction": "in", "ytick.direction": "in",
                     "legend.fontsize": 8.5, "legend.frameon": False, "savefig.dpi": 300})
WIDTH = 6.6


def save(fig, name):
    fig.savefig(ROOT / f"figures/{name}.png")
    plt.close(fig)


def pick(rows, key, **want):
    names = ("link", "source", "delay", "snr", "limit")
    return np.array([r[key] for k, r in rows.items() if all(dict(zip(names, k))[a] == b for a, b in want.items())])


def grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, lw=0.5)
    ax.set_axisbelow(True)


def tradeoff_figure(results):
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.8), sharex=True)
    beside = {"price only": (-7, -4, "right"), "eased outer loop": (0, -13, "center"), "fixed 2 dB margin": (6, -3, "left"), "outer loop": (-6, -9, "right"),
              "scaled margin": (-6, -3, "right"), "priced": (4, 9, "right")}
    for i, (ax, limit) in enumerate(zip(axes, (0.05, 0.01))):
        for name, (color, marker, label) in LOOK.items():
            kept = 100 * np.mean(pick(results["linear", name], "loss", limit=limit) <= 1.1 * limit)
            good = 100 * pick(results["linear", name], "of_ideal", limit=limit).mean()
            ax.scatter(kept, good, s=60 if name == "priced" else 34, color=color, marker=marker, lw=0, zorder=3)
            dx, dy, side = beside.get(name, (6, -3, "left"))
            if limit == 0.01 and name == "eased outer loop":
                dx, dy, side = 6, -9, "left"
            if limit == 0.05 and name == "fixed 2 dB margin":
                dx, dy, side = -6, -3, "right"
            if limit == 0.01 and name in ("outer loop", "scaled margin", "price only"):
                dx, dy, side = {"outer loop": (6, -3, "left"), "scaled margin": (6, -7, "left"), "price only": (-6, 2, "right")}[name]
            if limit == 0.01 and name == "priced":
                dx, dy, side = 3, 7, "left"
            ax.annotate(label.replace("Price and honesty loops", "Both loops (ours)"), (kept, good), (dx, dy),
                        textcoords="offset points", ha=side, fontsize=8.5, fontweight="bold" if name == "priced" else "normal")
        ax.set_title(f"({'ab'[i]}) Loss limit {limit:.0%}", loc="left")
        ax.set(xlim=(35, 104), xlabel="Cases that kept the limit, %", ylim=((77.5, 87.5), (66, 86))[i])
        ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator((2, 5)[i]))
        grid(ax, "both")
    axes[0].set_ylabel("Goodput, % of ideal")
    fig.tight_layout()
    save(fig, "tradeoff")


def delay_figure(results):
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.6), sharey=True)
    for i, (ax, limit) in enumerate(zip(axes, (0.05, 0.01))):
        for name in ("limit per slot", "outer loop", "eased outer loop", "priced"):
            color, marker, label = LOOK[name]
            v = [100 * pick(results["linear", name], "of_ideal", limit=limit, delay=d).mean() for d in DELAYS]
            ax.plot(range(4), v, color=color, marker=marker, ms=4.5, lw=1.4, label=label, zorder=4 if name == "priced" else 3,
                    ls=(0, (3, 2)) if name in ("limit per slot", "eased outer loop") else "-")
        ax.set_title(f"({'ab'[i]}) Loss limit {limit:.0%}", loc="left")
        ax.set_xticks(range(4), [20 * d for d in DELAYS])
        ax.set_xlabel("Feedback delay, ms")
        grid(ax)
    axes[0].set_ylabel("Goodput, % of ideal")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=4, handlelength=2.2, columnspacing=1.2, handletextpad=0.4)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    save(fig, "delay")


def record_figure(results):
    fig, axes = plt.subplots(1, 4, figsize=(WIDTH, 3.4), sharey=True, width_ratios=(1.1, 1, 1.1, 1))
    links = data.LINKS[::-1]
    for j, limit in enumerate((0.05, 0.01)):
        for name, dy in (("outer loop", 0.25), ("eased outer loop", 0), ("priced", -0.25)):
            color, marker, label = LOOK[name]
            for y, link in enumerate(links):
                for ax, key in ((axes[2 * j], "loss"), (axes[2 * j + 1], "of_ideal")):
                    v = 100 * pick(results["linear", name], key, link=link, limit=limit)
                    ax.plot([v.min(), v.max()], [y + dy] * 2, color=color, lw=1.6, alpha=0.5, solid_capstyle="round")
                    ax.scatter(v.mean(), y + dy, s=15, color=color, marker=marker, lw=0, zorder=3, label=label if y == 0 else None)
        axes[2 * j].axvline(100 * limit, color=INK, lw=0.8, ls=(0, (4, 3)))
        axes[2 * j].set(xlim=(-0.3, (10.5, 13)[j]), xlabel="Loss, %")
        axes[2 * j + 1].set(xlim=(-2, 103), xlabel="Goodput, % of ideal")
        for k in (0, 1):
            axes[2 * j + k].set_title(f"({'abcd'[2 * j + k]}) limit {limit:.0%}", loc="left")
    axes[0].set_xticks((0, 5, 10))
    axes[2].set_xticks((0, 1, 5, 10))
    axes[0].set_yticks(range(7), links)
    for ax in axes:
        for y in np.arange(0.5, 6):
            ax.axhline(y, color=GRID, lw=0.5)
        grid(ax, "x")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper right", ncol=3, handletextpad=0.2)
    fig.tight_layout(rect=(0, 0, 1, 0.95), w_pad=0.5)
    save(fig, "records")


def step_figure(results):
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 2.5), sharey=True)
    a, b = SETTINGS["priced"]
    shades = {"outer loop": ("#b9d0ea", "#7ba7d7", "#2f6db3", "#173a63"), "eased outer loop": ("#b4dccf", "#6fb9a2", "#1b8a6b", "#0c4536"),
              "priced": ("#f6c6a5", "#ec9560", "#d9601a", "#873607")}
    ours = {a / 3: f"priced {a / 3} {b}", a: "priced", a * 3: f"priced {a * 3} {b}"}
    for i, (ax, name) in enumerate(zip(axes, shades)):
        steps = ours if name == "priced" else {s: f"{name} {s}" for s in STEPS}
        for d, color in zip(DELAYS, shades[name]):
            v = [100 * pick(results["linear", n], "of_ideal", delay=d).mean() for n in steps.values()]
            ax.plot(list(steps), v, color=color, marker=LOOK[name][1], ms=4, lw=1.4, label=f"{20 * d} ms")
        ax.set(xscale="log", ylim=(0, 100), xlim=(0.024, 3.8), xlabel="Step $a$" if name == "priced" else "Step $c$, dB")
        ax.set_xticks(STEPS, [f"{t:g}" for t in STEPS])
        ax.minorticks_off()
        ax.set_title(f"({'abc'[i]}) {LOOK[name][2]}", loc="left")
        ax.legend(title="delay", loc="lower left", handlelength=1.5, labelspacing=0.2)
        grid(ax)
    axes[0].set_ylabel("Goodput, % of ideal")
    fig.tight_layout(w_pad=0.6)
    save(fig, "steps")


def example_figure(link="chamber mixed B", delay=5, snr=14.0, limit=0.05, seconds=12):
    model = Linear(delay).fit(*data.examples("random simulation", link, delay))
    X, future = data.windows(data.split(data.load()[link])[2], delay)
    f, table = model.predict(X), loss_table(future, np.array([snr]))
    power = data.slot_power(future) + snr
    a, b = SETTINGS["priced"]
    runs = {"outer loop": Margin(1.0, SETTINGS["outer loop"][str(delay)]), "priced": Priced(a, b)}
    out = {n: run(c, f, table, delay, np.array([snr]), np.array([limit])) for n, c in runs.items()}
    n = int(seconds / data.SLOT)
    # the stretch, after the first minute, with the widest range of power
    start = max(range(3000, len(power) - n, 50), key=lambda i: np.ptp(np.percentile(power[i:i + n], (5, 95))))
    part, t = slice(start, start + n), np.arange(n) * data.SLOT
    fig, axes = plt.subplots(3, 1, figsize=(WIDTH, 4.1), sharex=True, constrained_layout=True, height_ratios=(1, 1, 0.55))
    for i, (ax, (name, (modes, losses, prices))) in enumerate(zip(axes, out.items())):
        color, _, label = LOOK[name]
        need = np.where(modes[part, 0] >= 0, SNR[np.maximum(modes[part, 0], 0)], np.nan)
        for k in np.flatnonzero(losses[part, 0] > 0.2):
            ax.axvspan(t[k], t[k] + data.SLOT, color="#f3b6b6", lw=0)
        ax.plot(t, power[part], color=TEAL, lw=0.8, label="received SNR")
        ax.step(t, need, where="post", color=color, lw=1.2, label="needed by the mode")
        sent = modes[part, 0] >= 0
        ax.set_title(f"({'ab'[i]}) {label}: {100 * losses[part, 0].sum() / max(sent.sum(), 1):.1f}% lost, "
                     f"{100 * (1 - sent.mean()):.0f}% paused", loc="left")
        ax.set(ylabel="SNR, dB")
        ax.legend(loc="lower right", bbox_to_anchor=(1.01, 0.97), ncol=2, handlelength=1.5, borderaxespad=0)
        grid(ax)
    axes[2].plot(t, out["priced"][2][part, 0], color=LOOK["priced"][0], lw=1.2)
    axes[2].set_title(r"(c) Price $\lambda$", loc="left")
    axes[2].set(ylabel="bit/s/Hz", xlabel="Time, s", xlim=(0, t[-1]), ylim=(0, None))
    grid(axes[2])
    save(fig, "example")


if __name__ == "__main__":
    results = cases()
    tradeoff_figure(results)
    delay_figure(results)
    record_figure(results)
    step_figure(results)
    example_figure()
