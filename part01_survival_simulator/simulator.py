"""Synthetic trade generation and account rules."""

from dataclasses import dataclass

import numpy as np

# Markov regime model. These values are assumed, not fitted to market data.
GOOD_WIN_PROB = 0.65
BAD_WIN_PROB = 0.45
STAY_PROB = 0.90
START_GOOD_PROB = 0.50

# Without a trade cap, a path still has to stop somewhere if it never reaches
# either line (for example, a very small risk per trade). Paths that get this far
# are reported as unresolved.
SAFETY_LIMIT = 1_000_000

UNRESOLVED, PASS, BREACH = 0, 1, 2

_BLOCK = 64          # trades drawn at a time
_TOLERANCE = 1e-6    # dollars; keeps "touching the line" safe from float error


@dataclass(frozen=True)
class Rules:
    """Account rules and trade sizes. Win and loss are in R; risk is 1R in dollars."""

    avg_win: float = 1.0
    avg_loss: float = 1.0
    risk: float = 200.0
    target: float = 3000.0
    drawdown: float = 2000.0
    max_trades: int | None = None

    def __post_init__(self):
        for name in ("avg_win", "avg_loss", "risk", "target", "drawdown"):
            value = getattr(self, name)
            if not (np.isfinite(value) and value > 0):
                raise ValueError(f"{name} must be a positive number, got {value}")
        if self.max_trades is not None and self.max_trades < 1:
            raise ValueError("max_trades must be at least 1")


class IndependentModel:
    """Every trade has the same win probability."""

    name = "independent"

    def __init__(self, win_prob):
        if not 0 <= win_prob <= 1:
            raise ValueError(f"win probability must be between 0 and 1, got {win_prob}")
        self.win_prob = win_prob

    def start(self, rng, n_paths):
        return np.zeros(n_paths, dtype=bool)  # no state to carry

    def draw(self, rng, state, n_trades):
        wins = rng.random((len(state), n_trades)) < self.win_prob
        return wins, state


class MarkovModel:
    """Two regimes (good and bad). State is True while in the good regime."""

    name = "markov"

    def start(self, rng, n_paths):
        return rng.random(n_paths) < START_GOOD_PROB

    def draw(self, rng, state, n_trades):
        wins = np.empty((len(state), n_trades), dtype=bool)
        good = state
        for i in range(n_trades):
            win_prob = np.where(good, GOOD_WIN_PROB, BAD_WIN_PROB)
            wins[:, i] = rng.random(len(good)) < win_prob
            # The regime may switch after each trade.
            good = good ^ (rng.random(len(good)) >= STAY_PROB)
        return wins, good


def generate_trades(model, n_paths, n_trades, rng):
    """Boolean array (n_paths, n_trades), True for a win. Ignores account rules."""
    wins, _ = model.draw(rng, model.start(rng, n_paths), n_trades)
    return wins


@dataclass
class Result:
    outcomes: np.ndarray  # PASS, BREACH or UNRESOLVED for each path
    trades: np.ndarray    # number of trades each path took

    def _rate(self, code):
        return float(np.mean(self.outcomes == code))

    @property
    def pass_rate(self):
        return self._rate(PASS)

    @property
    def breach_rate(self):
        return self._rate(BREACH)

    @property
    def unresolved_rate(self):
        return self._rate(UNRESOLVED)


def simulate(model, rules, n_paths=100_000, seed=42):
    """Run every path until it passes, breaches or runs out of trades."""
    if n_paths < 1:
        raise ValueError("n_paths must be at least 1")
    rng = np.random.default_rng(seed)
    cap = rules.max_trades or SAFETY_LIMIT
    win_dollars = rules.avg_win * rules.risk
    loss_dollars = rules.avg_loss * rules.risk

    outcomes = np.full(n_paths, UNRESOLVED, dtype=np.int8)
    trades = np.full(n_paths, cap, dtype=np.int64)
    active = np.arange(n_paths)
    win_count = np.zeros(n_paths, dtype=np.int64)
    state = model.start(rng, n_paths)
    done = 0

    while active.size and done < cap:
        block = min(_BLOCK, cap - done)
        wins, state = model.draw(rng, state, block)
        # P&L is rebuilt from win and loss counts, so rounding never accumulates.
        total_wins = win_count[:, None] + np.cumsum(wins, axis=1)
        total_losses = done + np.arange(1, block + 1) - total_wins
        pnl = total_wins * win_dollars - total_losses * loss_dollars

        passed = pnl >= rules.target - _TOLERANCE
        stopped = passed | (pnl <= -rules.drawdown + _TOLERANCE)
        finished = stopped.any(axis=1)
        first = stopped.argmax(axis=1)

        rows = np.flatnonzero(finished)
        outcomes[active[rows]] = np.where(passed[rows, first[rows]], PASS, BREACH)
        trades[active[rows]] = done + first[rows] + 1

        keep = ~finished
        active = active[keep]
        win_count = total_wins[keep, -1]
        state = state[keep]
        done += block

    return Result(outcomes, trades)


def sample_curves(model, rules, n_paths=40, seed=42):
    """Cumulative P&L of a few paths, each cut off where it stops."""
    result = simulate(model, rules, n_paths, seed)
    # Replaying with the same seed and path count gives the same trades.
    rng = np.random.default_rng(seed)
    longest = int(result.trades.max())
    state = model.start(rng, n_paths)
    active = np.arange(n_paths)
    wins = np.zeros((n_paths, longest), dtype=bool)
    done = 0
    cap = rules.max_trades or SAFETY_LIMIT
    while active.size and done < longest:
        block = min(_BLOCK, cap - done)
        drawn, state = model.draw(rng, state, block)
        width = min(block, longest - done)
        wins[active, done:done + width] = drawn[:, :width]
        done += block
        keep = result.trades[active] > done
        active = active[keep]
        state = state[keep]

    step = np.where(wins, rules.avg_win * rules.risk, -rules.avg_loss * rules.risk)
    pnl = np.cumsum(step, axis=1)
    curves = [
        np.concatenate(([0.0], pnl[i, : result.trades[i]])) for i in range(n_paths)
    ]
    return curves, result.outcomes
