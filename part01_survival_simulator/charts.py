"""1920x1080 PNG charts, saved to output/."""

from dataclasses import replace
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MaxNLocator, PercentFormatter

from simulator import (
    BAD_WIN_PROB,
    BREACH,
    GOOD_WIN_PROB,
    PASS,
    STAY_PROB,
    UNRESOLVED,
    IndependentModel,
    MarkovModel,
    sample_curves,
    simulate,
)
from stats import markov_long_run_win_rate, streak_distribution

OUTPUT_DIR = Path(__file__).parent / "output"

# Fonts ship with the project (SIL Open Font License), so charts look the same
# on any machine.
FONT_DIR = Path(__file__).parent / "assets" / "fonts"
TITLE_FONT = FONT_DIR / "Newsreader72pt-Italic.ttf"
BODY_FONT = FONT_DIR / "OpenSauceSans-Light.ttf"
font_manager.fontManager.addfont(BODY_FONT)

SURFACE = "#ffffff"
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"
BLUE = "#276dd4"    # pass
ORANGE = "#BA4545"  # breach
GRAY = "#b5b5b5"    # unresolved

OUTCOMES = [(PASS, "Pass", BLUE), (BREACH, "Breach", ORANGE),
            (UNRESOLVED, "Unresolved", GRAY)]

# 19.2 x 10.8 inches at 100 dpi is 1920 x 1080.
STYLE = {
    "font.family": font_manager.FontProperties(fname=BODY_FONT).get_name(),
    "font.weight": 300,
    "axes.labelweight": 300,
    "font.size": 24,
    "text.parse_math": False,  # "$" means dollars, not maths
    "text.color": TEXT,
    "axes.labelcolor": TEXT,
    "axes.edgecolor": GRID,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
}


def _describe(model):
    if model.name == "markov":
        return (f"Markov regimes (assumed): {GOOD_WIN_PROB:.0%} / {BAD_WIN_PROB:.0%} "
                f"win, {STAY_PROB:.0%} stay, 50/50 start")
    return f"Independent trades, {model.win_prob:.0%} win rate"


def _account(rules, risk=True):
    parts = [f"Win +{rules.avg_win:g}R, loss -{rules.avg_loss:g}R"]
    if risk:
        parts.append(f"1R = ${rules.risk:,.0f}")
    parts += [f"target ${rules.target:,.0f}",
              f"static drawdown ${rules.drawdown:,.0f}",
              f"trade cap {rules.max_trades}" if rules.max_trades else "no trade cap"]
    return ", ".join(parts)


def _figure(title, subtitle, footer):
    fig, ax = plt.subplots(figsize=(19.2, 10.8), dpi=100)
    fig.text(0.04, 0.945, title,
             fontproperties=font_manager.FontProperties(fname=TITLE_FONT, size=46))
    fig.text(0.04, 0.89, subtitle, fontsize=26, color=MUTED)
    fig.text(0.04, 0.03, "\n".join(footer), fontsize=20, color=MUTED, linespacing=1.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    return fig, ax


def _save(fig, name):
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"{name}.png"
    fig.savefig(path, dpi=100)
    plt.close(fig)
    return path


def _footer(first, n_paths, seed):
    return [first, f"Synthetic trades, fixed risk, no costs. {n_paths:,} simulated "
                   f"path(s), seed {seed}. Passing here does not mean getting a payout."]


def equity_chart(model, rules, n_paths, seed, n_curves=40):
    result = simulate(model, rules, n_paths, seed)
    curves, outcomes = sample_curves(model, rules, n_curves, seed)
    with plt.rc_context(STYLE):
        fig, ax = _figure(
            f"{n_curves} sample accounts with the same rules",
            f"{_describe(model)}, ${rules.risk:,.0f} risk per trade",
            _footer(_account(rules), n_paths, seed))
        fig.subplots_adjust(left=0.09, right=0.84, top=0.79, bottom=0.21)
        colors = {code: color for code, _, color in OUTCOMES}
        for curve, outcome in zip(curves, outcomes):
            color = colors[int(outcome)]
            ax.plot(range(len(curve)), curve, color=color, linewidth=2, alpha=0.75)
            ax.plot(len(curve) - 1, curve[-1], "o", color=color, markersize=9,
                    markeredgecolor=SURFACE, markeredgewidth=2)
        for level, label in ((rules.target, "Target"), (-rules.drawdown, "Breach")):
            ax.axhline(level, color=TEXT, linewidth=2, linestyle="--")
            ax.annotate(f"{label}\n{_money(level)}", (1.01, level),
                        xycoords=("axes fraction", "data"), va="center", fontsize=24)
        ax.axhline(0, color=MUTED, linewidth=1)
        ax.set_xlabel("Trade number")
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _money(v)))
        ax.grid(axis="y", color=GRID)
        ax.set_xlim(left=0)
        rates = {PASS: result.pass_rate, BREACH: result.breach_rate,
                 UNRESOLVED: result.unresolved_rate}
        handles = [Line2D([], [], color=c, linewidth=6,
                          label=f"{name}: {rates[code]:.1%}")
                   for code, name, c in OUTCOMES if rates[code] > 0]
        fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.03, 0.865),
                   ncols=3, frameon=False, fontsize=24)
        fig.text(0.96, 0.835, f"Rates from all {n_paths:,} paths", ha="right",
                 fontsize=20, color=MUTED)
        return _save(fig, "equity_curves")

def one_curve(model, rules, n_paths, seed, n_curves=1):
    result = simulate(model, rules, n_paths, seed)
    curves, outcomes = sample_curves(model, rules, n_curves, seed)
    with plt.rc_context(STYLE):
        fig, ax = _figure(
            f"one sample account with the same rules",
            f"{_describe(model)}, ${rules.risk:,.0f} risk per trade",
            _footer(_account(rules), n_paths, seed))
        fig.subplots_adjust(left=0.09, right=0.84, top=0.79, bottom=0.21)
        colors = {code: color for code, _, color in OUTCOMES}
        for curve, outcome in zip(curves, outcomes):
            color = colors[int(outcome)]
            ax.plot(range(len(curve)), curve, color=color, linewidth=2, alpha=0.75)
            ax.plot(len(curve) - 1, curve[-1], "o", color=color, markersize=9,
                    markeredgecolor=SURFACE, markeredgewidth=2)
        for level, label in ((rules.target, "Target"), (-rules.drawdown, "Breach")):
            ax.axhline(level, color=TEXT, linewidth=2, linestyle="--")
            ax.annotate(f"{label}\n{_money(level)}", (1.01, level),
                        xycoords=("axes fraction", "data"), va="center", fontsize=24)
        ax.axhline(0, color=MUTED, linewidth=1)
        ax.set_xlabel("Trade number")
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _money(v)))
        ax.grid(axis="y", color=GRID)
        ax.set_xlim(left=0)
        fig.text(0.96, 0.835, f"Rates from all {n_paths:,} paths", ha="right",
                 fontsize=20, color=MUTED)
        return _save(fig, "single_curve")


def _money(value):
    return f"-${-value:,.0f}" if value < 0 else f"${value:,.0f}"


def _outcome_bars(name, title, subtitle, footer, rows):
    """One 100% bar per (label, Result): pass, breach, unresolved."""
    with plt.rc_context(STYLE):
        fig, ax = _figure(title, subtitle, footer)
        fig.subplots_adjust(left=0.19, right=0.96, top=0.77,
                            bottom=0.13 + 0.035 * len(footer))
        for y, (_, result) in enumerate(rows):
            left = 0.0
            for rate, color in ((result.pass_rate, BLUE),
                                (result.breach_rate, ORANGE),
                                (result.unresolved_rate, GRAY)):
                ax.barh(y, rate, left=left, height=0.56, color=color,
                        edgecolor=SURFACE, linewidth=2)
                if rate >= 0.07:
                    ax.text(left + rate / 2, y, f"{rate:.1%}", ha="center",
                            va="center", fontsize=34, color=TEXT)
                left += rate
        ax.set_yticks(range(len(rows)), [label for label, _ in rows], fontsize=30)
        ax.tick_params(axis="y", length=0, labelcolor=TEXT)
        ax.invert_yaxis()
        ax.set_xlim(0, 1)
        ax.xaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.spines["left"].set_visible(False)
        shown = [(PASS, "pass_rate"), (BREACH, "breach_rate"),
                 (UNRESOLVED, "unresolved_rate")]
        present = {code for code, attr in shown
                   if any(getattr(r, attr) > 0 for _, r in rows)}
        handles = [plt.Rectangle((0, 0), 1, 1, color=c, label=label)
                   for code, label, c in OUTCOMES if code in present]
        fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.03, 0.865),
                   ncols=3, frameon=False, fontsize=26)
        return _save(fig, name)


def win_rate_chart(rules, n_paths, seed):
    rules = replace(rules, avg_win=1.0, avg_loss=1.0)
    rows = [(f"{p:.0%} win rate",
             simulate(IndependentModel(p), rules, n_paths, seed))
            for p in (0.45, 0.50, 0.55)]
    return _outcome_bars(
        "win_rate", "Same rules that lead to three win rates",
        f"Independent trades, equal win and loss, ${rules.risk:,.0f} risk per trade",
        _footer(_account(rules), n_paths, seed), rows)


def risk_chart(model, rules, n_paths, seed):
    rows = [(f"${risk:,.0f} per trade",
             simulate(model, replace(rules, risk=float(risk)), n_paths, seed))
            for risk in (200, 400)]
    return _outcome_bars(
        "risk", "$200 vs $400 risk per trade", _describe(model),
        _footer(_account(rules, risk=False), n_paths, seed), rows)


def markov_chart(rules, n_paths, seed):
    average = markov_long_run_win_rate()
    rows = [(label, simulate(model, rules, n_paths, seed))
            for label, model in (("Independent", IndependentModel(average)),
                                 ("Markov", MarkovModel()))]
    footer = _footer(_account(rules), n_paths, seed)
    footer.insert(0, f"{_describe(MarkovModel())}. Not fitted to market data.")
    return _outcome_bars(
        "independent_vs_markov", f"Same {average:.0%} win rate, clustered or not",
        f"Both win {average:.0%} in the long run, ${rules.risk:,.0f} risk per trade",
        footer, rows)


def streak_chart(model, n_trades, n_paths, seed):
    probs = streak_distribution(model, n_trades, n_paths, seed)
    visible = [k for k, p in enumerate(probs) if p >= 0.005]
    low, high = min(visible), max(visible)
    ks = range(low, high + 1)
    with plt.rc_context(STYLE):
        footer = [f"All {n_trades} trades are counted; account rules do not stop "
                  "a path.",
                  f"Synthetic trades. {n_paths:,} simulated paths, seed {seed}. "
                  f"Streaks under {low} or over {high} are under 0.5% each and not shown."]
        fig, ax = _figure(
            f"Longest losing streak in {n_trades} trades", _describe(model), footer)
        fig.subplots_adjust(left=0.08, right=0.96, top=0.82, bottom=0.21)
        ax.bar(ks, [probs[k] for k in ks], width=0.8, color=BLUE)
        for k in ks:
            if probs[k] >= 0.005:
                ax.annotate(f"{probs[k]:.0%}", (k, probs[k]), xytext=(0, 6),
                            textcoords="offset points", ha="center", fontsize=24)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=20))
        ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.set_xlabel("Losses in a row (longest streak)")
        ax.set_ylabel("Share of paths")
        ax.grid(axis="y", color=GRID)
        ax.set_axisbelow(True)
        return _save(fig, "losing_streaks")
