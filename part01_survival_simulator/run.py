"""Command-line entry point. Run `python run.py --help`."""

import argparse
import sys

import charts
from simulator import IndependentModel, MarkovModel, Rules, simulate
from stats import streak_distribution

CHARTS = ("equity", "single", "winrate", "risk", "markov", "streaks")

# Settings a chart sets for itself, so the matching flags have no effect on it.
FIXED_BY_CHART = {
    "winrate": ("model", "win_rate", "avg_win", "avg_loss", "streak_trades"),
    "risk": ("risk", "streak_trades"),
    "markov": ("model", "win_rate", "streak_trades"),
    "equity": ("streak_trades",),
    "single": ("streak_trades",),
    "streaks": ("avg_win", "avg_loss", "risk", "target", "drawdown", "max_trades"),
}

DEFAULTS = {
    "model": "independent", "win_rate": 0.55, "avg_win": 1.0, "avg_loss": 1.0,
    "risk": 400.0, "target": 3000.0, "drawdown": 2000.0, "max_trades": None,
    "streak_trades": 100,
}


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Can your risk per trade survive the account's rules? "
                    "Synthetic trades only.")
    add = parser.add_argument
    add("--model", choices=("independent", "markov"), help="default: independent")
    add("--win-rate", type=float, help="0 to 1, independent model (default 0.55)")
    add("--avg-win", type=float, help="win size in R (default 1)")
    add("--avg-loss", type=float, help="loss size in R, positive (default 1)")
    add("--risk", type=float, help="dollars equal to 1R (default 400)")
    add("--target", type=float, help="profit target in dollars (default 3000)")
    add("--drawdown", type=float, help="static drawdown in dollars (default 2000)")
    add("--max-trades", type=int, help="trade cap (default: none)")
    add("--paths", type=int, default=100_000, help="default 100000")
    add("--seed", type=int, default=42, help="default 42")
    add("--streak-trades", type=int,
        help="trades used for losing streaks (default 100)")
    add("--chart", choices=CHARTS + ("all",),
        help="save a chart to output/ instead of printing results")
    args = parser.parse_args(argv)

    if args.chart and args.chart != "all":
        for name in FIXED_BY_CHART[args.chart]:
            if getattr(args, name) is not None:
                print(f"Note: --{name.replace('_', '-')} has no effect on the "
                      f"{args.chart} chart.", file=sys.stderr)
    if args.model == "markov" and args.win_rate is not None:
        print("Note: --win-rate has no effect on the markov model.", file=sys.stderr)
    for name, value in DEFAULTS.items():
        if getattr(args, name) is None:
            setattr(args, name, value)
    return parser, args


def make_chart(name, model, rules, args):
    common = (args.paths, args.seed)
    if name == "single":
        return charts.one_curve(model, rules, *common)
    if name == "equity":
        return charts.equity_chart(model, rules, *common)
    if name == "winrate":
        return charts.win_rate_chart(rules, *common)
    if name == "risk":
        return charts.risk_chart(model, rules, *common)
    if name == "markov":
        return charts.markov_chart(rules, *common)
    return charts.streak_chart(model, args.streak_trades, *common)


def print_results(model, rules, args):
    result = simulate(model, rules, args.paths, args.seed)
    probs = streak_distribution(model, args.streak_trades, args.paths, args.seed)

    if model.name == "markov":
        print("Model: Markov regimes (assumed, not fitted to market data)")
    else:
        print(f"Model: independent trades, {model.win_prob:.1%} win rate")
    cap = rules.max_trades or "none"
    print(f"Win +{rules.avg_win:g}R, loss -{rules.avg_loss:g}R, "
          f"1R = ${rules.risk:,.0f}")
    print(f"Target ${rules.target:,.0f}, static drawdown ${rules.drawdown:,.0f}, "
          f"trade cap {cap}")
    print(f"{args.paths:,} paths, seed {args.seed}, no costs\n")
    print(f"Pass        {result.pass_rate:7.1%}")
    print(f"Breach      {result.breach_rate:7.1%}")
    print(f"Unresolved  {result.unresolved_rate:7.1%}\n")
    print(f"Longest losing streak in {args.streak_trades} trades")
    print("  Streak   Exactly   At least")
    at_least = 1.0
    for k, p in enumerate(probs):
        if at_least < 0.001:
            break
        if p >= 0.001:
            print(f"  {k:>6}   {p:7.1%}   {at_least:8.1%}")
        at_least -= p


def main(argv=None):
    parser, args = parse_args(argv)
    try:
        rules = Rules(args.avg_win, args.avg_loss, args.risk, args.target,
                      args.drawdown, args.max_trades)
        model = (MarkovModel() if args.model == "markov"
                 else IndependentModel(args.win_rate))
        if args.paths < 1 or args.streak_trades < 1:
            raise ValueError("--paths and --streak-trades must be at least 1")
        if not args.chart:
            print_results(model, rules, args)
            return
        for name in CHARTS if args.chart == "all" else (args.chart,):
            print(f"Saved {make_chart(name, model, rules, args)}")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
