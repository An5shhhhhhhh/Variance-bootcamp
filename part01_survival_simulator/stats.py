"""Expectancy, losing streaks, session odds and Markov facts."""

from math import comb

import numpy as np

from simulator import (
    BAD_WIN_PROB,
    GOOD_WIN_PROB,
    STAY_PROB,
    generate_trades,
)

_CHUNK = 10_000  # paths per batch, to limit memory


def expectancy(win_prob, avg_win, avg_loss):
    """Average result of one trade, in R. avg_loss is a positive number."""
    return win_prob * avg_win - (1 - win_prob) * avg_loss


def longest_losing_streaks(wins):
    """Longest run of losses in each row of a boolean win array."""
    current = np.zeros(len(wins), dtype=np.int64)
    longest = np.zeros(len(wins), dtype=np.int64)
    for column in wins.T:
        current = np.where(column, 0, current + 1)
        np.maximum(longest, current, out=longest)
    return longest


def streak_distribution(model, n_trades, n_paths=100_000, seed=42):
    """probs[k] = chance that the longest losing streak is exactly k.

    Uses all n_trades of every path; account rules do not cut paths short.
    """
    if n_trades < 1 or n_paths < 1:
        raise ValueError("n_trades and n_paths must be at least 1")
    rng = np.random.default_rng(seed)
    counts = np.zeros(n_trades + 1, dtype=np.int64)
    for start in range(0, n_paths, _CHUNK):
        size = min(_CHUNK, n_paths - start)
        wins = generate_trades(model, size, n_trades, rng)
        counts += np.bincount(longest_losing_streaks(wins), minlength=n_trades + 1)
    return counts / n_paths


def streak_probability(win_prob, n_trades, length):
    """Exact chance of at least `length` losses in a row (independent trades)."""
    if length < 1:
        return 1.0
    alive = np.zeros(length)  # alive[j]: no streak yet, currently j losses in a row
    alive[0] = 1.0
    for _ in range(n_trades):
        nxt = np.zeros(length)
        nxt[0] = alive.sum() * win_prob
        nxt[1:] = alive[:-1] * (1 - win_prob)
        alive = nxt
    return float(1 - alive.sum())


def session_positive_probability(
    win_prob, avg_win, avg_loss, n_trades, opening_losses=0
):
    """Exact chance a session ends above zero (independent trades).

    n_trades is the whole session, including any opening losses already taken.
    """
    if not 0 <= opening_losses <= n_trades:
        raise ValueError("opening_losses must be between 0 and n_trades")
    left = n_trades - opening_losses
    total = 0.0
    for wins in range(left + 1):
        net = wins * avg_win - (left - wins + opening_losses) * avg_loss
        if net > 1e-9:
            total += comb(left, wins) * win_prob**wins * (1 - win_prob) ** (left - wins)
    return total


def markov_long_run_win_rate():
    # Both regimes switch at the same rate, so each gets half the time.
    return (GOOD_WIN_PROB + BAD_WIN_PROB) / 2


def markov_win_rate_after_loss():
    good_loss = 1 - GOOD_WIN_PROB
    bad_loss = 1 - BAD_WIN_PROB
    was_good = good_loss / (good_loss + bad_loss)
    now_good = was_good * STAY_PROB + (1 - was_good) * (1 - STAY_PROB)
    return now_good * GOOD_WIN_PROB + (1 - now_good) * BAD_WIN_PROB
