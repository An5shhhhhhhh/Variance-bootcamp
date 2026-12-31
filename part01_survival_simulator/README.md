# Prop Survival Simulator

Part 1: You NEED to Learn How to Lose · Video: [VIDEO LINK]

**Status: not built yet.** This page describes the planned version 1.

## The question

**Does your risk per trade survive your account's rules?**

## Example

Planned command. It does not run yet.

```bash
python survival_sim.py --win-rate 0.45 --avg-win 1.5 --avg-loss 1.0 --risk 200 --drawdown 2000 --target 3000 --max-trades 100
```

The numbers show the format only. They are not recommendations.

## Sample chart

> **[PLACEHOLDER: sample chart from a real run]**

<!-- After the first real run: ![Sample chart](assets/sample_chart.png) -->

## Inputs

| Input | Flag | Meaning |
|---|---|---|
| Win rate | `--win-rate` | Share of trades that win, from 0 to 1 |
| Average win | `--avg-win` | Size of a typical win, in R |
| Average loss | `--avg-loss` | Size of a typical loss, in R, as a positive number |
| Risk per trade | `--risk` | Dollars equal to 1R |
| Drawdown limit | `--drawdown` | Most you can lose from the starting balance, in dollars |
| Profit target | `--target` | Profit needed, in dollars |
| Max trades | `--max-trades` | Trades before a run stops |

## Outputs

| Output | Meaning |
|---|---|
| Target first | Chance of hitting the target before breaching |
| Breach first | Chance of breaching before hitting the target |
| Neither | Chance of reaching max trades with neither |
| Losing streaks | How often each longest losing streak happens |

## Assumptions

* Trades are synthetic and independent
* Every trade is a win or a loss, no breakeven
* All wins are the same size, all losses are the same size
* Risk per trade never changes
* Drawdown is **static**: the breach level never moves
* Touching the target or the limit counts as hitting it
* A run stops at target, breach or max trades

## Formulas

Symbols:

| Symbol | Meaning |
|---|---|
| p | Win rate |
| W, L | Average win and average loss, in R |
| r | Risk per trade, in dollars |
| D | Drawdown limit |
| T | Profit target |
| N | Max trades |
| S | Number of simulated runs: [TO BE DECIDED] |

**One trade**

```
X = +W × r    with probability p
X = −L × r    with probability 1 − p
```

**Running profit or loss after n trades**

```
E(0) = 0
E(n) = X(1) + X(2) + ... + X(n)
```

**How a run ends** (whichever comes first)

```
Target    E(n) ≥ T
Breach    E(n) ≤ −D
Neither   n = N and no target or breach
```

**Chances**

```
Chance of an ending = runs with that ending / S
```

**Losing streaks**

```
K = longest number of losses in a row within one run
Chance of streak k = runs where K = k / S
```

A run that stops early has fewer trades, so it has less room for a long streak.

## Limitations

* Real trades may not be independent (tilt, revenge trades, market conditions)
* Your win rate and R values are estimates, and may be wrong
* Not modeled:
  * Daily loss limits
  * Consistency rules
  * Minimum trading days
  * Contract limits
  * Commissions, fees and slippage
  * Open trade drawdown before a trade closes
  * Payout rules

## Planned

* Trailing drawdown (**planned**)
* CSV import of your own trades (**planned**)

## Disclaimer

Educational only. Not financial advice. Reaching a target in a simulation does **not** mean you will receive a payout.
