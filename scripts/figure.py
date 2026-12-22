"""Draw the main result: West Harlem's rat reports against what similar districts predict.

The prediction is the ten comparison districts' total, scaled so it matches West Harlem over
June 2022 to October 2024. Over the first full year of bins (June 2025 to May 2026), actual divided by predicted equals the main
estimate in outputs/results.json (checked below).

    python3 scripts/figure.py     # reads data/derived and outputs/results.json, writes outputs/fig_main.png
"""
from __future__ import annotations

import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
INK, MUTED, RED, BLUE = "#0b0b0b", "#52514e", "#e34948", "#2a78d6"


def series() -> tuple[pd.Series, pd.Series, dict]:
    """Monthly West Harlem counts, the scaled prediction, and the stored main estimate."""
    o1 = json.loads((ROOT / "outputs/results.json").read_text())["O1"]
    w = pd.read_csv(ROOT / "data/derived/o1_monthly.csv.gz").pivot(index="period", columns="district", values="rat_dedup")
    w.index = pd.PeriodIndex(w.index, freq="M")
    w = w.loc["2022-06":"2026-05"].fillna(0)
    actual, others = w["MN09"], w[o1["matched"]].sum(axis=1)
    pre = slice("2022-06", "2024-10")
    return actual, others * actual.loc[pre].sum() / others.loc[pre].sum(), o1


def main() -> None:
    actual, predicted, o1 = series()
    pilot = slice("2025-06", "2026-05")
    effect = actual.loc[pilot].sum() / predicted.loc[pilot].sum() - 1
    assert abs(effect - o1["effect"]) < 1e-3, (effect, o1["effect"])

    q = lambda s: s.groupby(np.arange(len(s)) // 3).sum()  # noqa: E731  June-August, September-November, ...
    a, p = q(actual), q(predicted)
    x = np.arange(len(a))
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(12, 4.6), width_ratios=[1.75, 1], facecolor="#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    ax.axvspan(11.5, 15.5, color="#f0efec", zorder=0)
    ax.text(13.5, 206, "First year of\nthe full rollout", ha="center", va="top", fontsize=9, color=MUTED)
    ax.axvspan(9.17, 11.5, facecolor="none", edgecolor="#d9d8d4", hatch="///", linewidth=0, zorder=0)
    ax.text(10.33, 206, "Left out\n(planned)", ha="center", va="top", fontsize=9, color=MUTED,
            bbox={"fc": "#fcfcfb", "ec": "none", "pad": 1})
    ax.plot(x, p, color=MUTED, linewidth=2, linestyle="--")
    ax.plot(x, a, color=RED, linewidth=2.4, marker="o", markersize=5)
    ax.text(0.1, 22, "Dashed: predicted from 10 similar districts", color=MUTED, fontsize=9.5)
    ax.text(0.1, 36, "Red: West Harlem", color=RED, fontsize=9.5, weight="bold")
    ax.set_ylim(0, 210)
    ax.set_xticks(x[::2], [f"{actual.index[3 * i].strftime('%b')}–{actual.index[3 * i + 2].strftime('%b %Y')}" for i in x[::2]],
                  fontsize=7.8, rotation=25, ha="right")
    ax.set_title("Rat reports to 311 each quarter", loc="left", fontsize=11, color=INK, weight="bold")

    bx.set_facecolor("#fcfcfb")
    others = 100 * (np.exp(np.array(list(o1["placebo_betas"].values()))) - 1)
    bx.hist(others, bins=np.arange(-70, 131, 10), color="#c9d8ea", edgecolor="#fcfcfb")
    bx.axvline(100 * o1["effect"], color=RED, linewidth=2.4)
    bx.text(100 * o1["effect"] + 4, bx.get_ylim()[1] * 0.97, f"West Harlem\n+{100 * o1['effect']:.0f}%", color=RED, fontsize=9.5,
            weight="bold", va="top")
    bx.set_xlabel("Reports against prediction, first full year (%)", fontsize=9, color=MUTED)
    bx.set_ylabel("Districts", fontsize=9, color=MUTED)
    bx.set_title(f"Same test on {len(others)} districts without bins", loc="left", fontsize=11, color=INK, weight="bold")
    for s in (ax, bx):
        for side in ("top", "right"):
            s.spines[side].set_visible(False)
        s.tick_params(colors=MUTED)
        s.grid(axis="y", color="#e1e0d9", linewidth=0.8)
        s.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(ROOT / "outputs/fig_main.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
