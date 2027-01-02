# Prop Survival Simulator

Part 1: You NEED to Learn How to Lose · 

## The question

**Can your risk per trade survive your account's rules?**

The tool makes up many sequences of trades, applies the account's profit target and drawdown limit to each, and counts how they end. It uses synthetic trades only.

## One command, one chart

Run this from this folder, after the [quick start](../README.md#quick-start):

```bash
python run.py --chart equity
```

![40 sample accounts with a 55% win rate and $400 risk: each line runs until it reaches +$3,000 or -$2,000](assets/sample_chart.png)

The defaults are an example, not a recommendation.

## Charts

Each chart is a 1920×1080 PNG saved to `output/`, with its assumptions printed on it.

| Chart | Command | File | Sets for itself |
|---|---|---|---|
| Sample equity curves | `python run.py --chart equity` | `equity_curves.png` | Nothing |
| 45%, 50% and 55% win rate | `python run.py --chart winrate` | `win_rate.png` | Model, win rate, win and loss of 1R |
| $200 vs $400 risk | `python run.py --chart risk` | `risk.png` | Risk |
| Independent vs Markov | `python run.py --chart markov` | `independent_vs_markov.png` | Model and win rate (55%) |
| Losing streaks | `python run.py --chart streaks` | `losing_streaks.png` | Ignores account rules and trade sizes |

`python run.py --chart all` saves all five.

Other flags still apply. For example, the gap between $200 and $400 risk is large at the default 55% win rate and small at 50%:

```bash
python run.py --chart risk --win-rate 0.5
```

Charts with the same name are overwritten.

## Inputs

| Flag | Meaning | Default |
|---|---|---|
| `--model` | `independent` or `markov` | `independent` |
| `--win-rate` | Share of trades that win, 0 to 1 (independent model only) | 0.55 |
| `--avg-win` | Size of every win, in R | 1 |
| `--avg-loss` | Size of every loss, in R, as a positive number | 1 |
| `--risk` | Dollars equal to 1R | 400 |
| `--target` | Profit needed to pass, in dollars | 3000 |
| `--drawdown` | Most you can lose from the starting balance, in dollars | 2000 |
| `--max-trades` | Trades before a path stops | No cap |
| `--paths` | Number of simulated paths | 100000 |
| `--seed` | Random seed; the same inputs and seed repeat the result | 42 |
| `--streak-trades` | Trades used for the losing streak count | 100 |

```bash
python run.py --win-rate 0.45 --avg-win 1.5 --risk 200 --max-trades 100
```

## Outputs

`python run.py` without `--chart` prints:

| Output | Meaning |
|---|---|
| Pass | Share of paths that reach the target first |
| Breach | Share of paths that hit the drawdown limit first |
| Unresolved | Share of paths that reach the trade cap with neither |
| Longest losing streak | Chance that the longest run of losses is exactly k, and at least k |

## Trade models

**Independent:** every trade has the same win probability.

**Markov:** trades come from a good regime (65% win) or a bad one (45% win). After each trade there is a 90% chance of staying in the same regime. Each path starts in either with 50% probability. This makes wins and losses cluster.

**The regimes are assumed. They are not fitted to market data.**

## Assumptions

* Every trade is a win or a loss, no breakeven
* All wins are the same size, all losses are the same size
* Risk per trade never changes
* No costs
* Drawdown is **static**: the breach level never moves
* Touching the target or the limit counts
* A path stops at the first of target or breach
* With no trade cap, a path that reaches neither line in 1,000,000 trades is counted as unresolved

## Formulas

| Symbol | Meaning |
|---|---|
| p | Win probability |
| W, L | Win and loss size, in R |
| r | Risk per trade, in dollars |
| D | Drawdown limit |
| T | Profit target |
| N | Trade cap |
| S | Number of paths |

**One trade**

```
X = +W × r    if it wins
X = −L × r    if it loses
```

**Running profit or loss**

```
E(0) = 0
E(n) = X(1) + X(2) + ... + X(n)
```

**How a path ends** (whichever comes first)

```
Pass         E(n) ≥ T
Breach       E(n) ≤ −D
Unresolved   n = N and neither
rate = paths with that ending / S
```

**Expectancy per trade, in R**

```
p × W − (1 − p) × L
```

With p = 40% and W = 2: +0.20R when L = 1, and −0.10R when L = 1.5.

**Losing streaks**

```
K = longest number of losses in a row in one path
chance of streak k = paths where K = k / S
```

All `--streak-trades` trades are counted. The account rules do not cut a path short here.

**Session odds** (independent trades)

```
P(session ends positive) = sum of C(m, w) × p^w × (1 − p)^(m − w)
```

Here m is the number of trades left and w the number of wins among them. The sum covers every w that leaves the session above zero, including losses already taken. With p = 40%, +2R/−1R and 5 trades: 66.3%, or 35.2% after two opening losses.

**Markov facts**

```
long-run win rate = (65% + 45%) / 2 = 55%
win rate right after a loss ≈ 53.2%
```

Expectancy and session odds are functions in `stats.py`. The command line does not print them.

## Limitations

* **Passing in a simulation does not mean getting a payout.** Payout rules are not modeled.
* Real trades may not be independent (tilt, revenge trades, market conditions)
* Your win rate and R values are estimates, and may be wrong
* Also not modeled:
  * Trailing drawdown
  * Daily loss limits
  * Consistency rules
  * Minimum trading days
  * Contract limits
  * Commissions, fees and slippage
  * Open trade drawdown before a trade closes

## Tests

From this folder:

```bash
python -m pytest
```

## Disclaimer

Educational only. Not financial advice. Reaching a target in a simulation does **not** mean you will receive a payout.
