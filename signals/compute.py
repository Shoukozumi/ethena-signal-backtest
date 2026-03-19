"""
compute.py — ENA Composite Entry/Exit Signal

Computes three normalized sub-signals from market data and combines them into
a single composite score in the range [-1, +1].

Input:  data/master_dataset.csv
Output: data/signals.csv
"""

import os
import pandas as pd
import numpy as np

# ── Paths ────────────────────────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")

# ── Signal thresholds ─────────────────────────────────────────────────────────
FUNDING_BULL = 1.0      # z-score > +1.0  → signal = +1 (high revenue environment)
FUNDING_BEAR = -0.5     # z-score < -0.5  → signal = -1

SUPPLY_BULL  = 0.05     # 30d growth > +5%  → signal = +1 (inflows accelerating)
SUPPLY_BEAR  = -0.10    # 30d growth < -10% → signal = -1

PS_CHEAP     = 10       # P/S < 10x  → signal = +1 (cheap vs. DeFi peers)
PS_EXPENSIVE = 30       # P/S > 30x  → signal = -1 (stretched; trim zone)


def _normalize(series: pd.Series, bear: float, bull: float,
               invert: bool = False) -> pd.Series:
    """
    Min-max normalize `series` to [-1, +1] between `bear` and `bull` bounds.
    Clips values outside the range. Set invert=True when low raw = bullish.
    """
    clipped = series.clip(lower=bear, upper=bull)
    normalized = (clipped - bear) / (bull - bear) * 2 - 1
    return -normalized if invert else normalized


def compute_signals(master: pd.DataFrame) -> pd.DataFrame:
    """
    Given the master dataset, return a DataFrame with per-signal scores and
    a composite score. All scores are in [-1, +1].

    Recommendation labels:
        composite > +0.60  → STRONG BUY
        composite > +0.30  → ACCUMULATE
        composite > -0.30  → HOLD
        composite > -0.60  → REDUCE
        else               → EXIT
    """
    sig = pd.DataFrame(index=master.index)

    # Signal 1: Funding Rate Regime
    if "funding_zscore" in master.columns:
        sig["signal_funding"] = _normalize(
            master["funding_zscore"], FUNDING_BEAR, FUNDING_BULL
        )
    else:
        sig["signal_funding"] = 0.0

    # Signal 2: USDe Supply Momentum
    if "usde_30d_growth" in master.columns:
        sig["signal_supply"] = _normalize(
            master["usde_30d_growth"], SUPPLY_BEAR, SUPPLY_BULL
        )
    else:
        sig["signal_supply"] = 0.0

    # Signal 3: Valuation (inverted — low P/S is bullish)
    if "p_s" in master.columns:
        sig["signal_valuation"] = _normalize(
            master["p_s"], PS_CHEAP, PS_EXPENSIVE, invert=True
        )
    else:
        sig["signal_valuation"] = 0.0

    # Composite: equal-weight average of active signals
    signal_cols = ["signal_funding", "signal_supply", "signal_valuation"]
    active = [c for c in signal_cols if (sig[c] != 0).any()]
    sig["composite"] = sig[active].mean(axis=1) if active else 0.0

    # Discrete recommendation
    sig["recommendation"] = "HOLD"
    sig.loc[sig["composite"] > 0.30, "recommendation"] = "ACCUMULATE"
    sig.loc[sig["composite"] > 0.60, "recommendation"] = "STRONG BUY"
    sig.loc[sig["composite"] < -0.30, "recommendation"] = "REDUCE"
    sig.loc[sig["composite"] < -0.60, "recommendation"] = "EXIT"

    return sig


def main():
    path_in  = os.path.join(DATA_DIR, "master_dataset.csv")
    path_out = os.path.join(DATA_DIR, "signals.csv")

    master = pd.read_csv(path_in, index_col=0, parse_dates=True)
    print(f"Loaded {len(master)} rows from {path_in}")

    signals = compute_signals(master)
    signals.to_csv(path_out)
    print(f"Saved signals to {path_out}")

    # Print current state
    latest = signals.dropna(subset=["composite"]).iloc[-1]
    print(f"\n=== Current Signal State ({signals.index[-1].date()}) ===")
    print(f"  Funding Signal:    {latest['signal_funding']:+.3f}")
    print(f"  Supply Signal:     {latest['signal_supply']:+.3f}")
    print(f"  Valuation Signal:  {latest['signal_valuation']:+.3f}")
    print(f"  Composite:         {latest['composite']:+.3f}")
    print(f"  Recommendation:    {latest['recommendation']}")


if __name__ == "__main__":
    main()
