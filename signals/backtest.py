"""
backtest.py — ENA Composite Signal Forward Return Analysis

Evaluates signal regime performance at 30-, 60-, and 90-day forward horizons.
Identifies historical episode entry points (first day composite crosses +0.3).

Input:  data/master_dataset.csv  +  data/signals.csv
Output: data/backtest_results.csv  +  printed summary table
"""

import os
import pandas as pd
import numpy as np

# ── Paths ────────────────────────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")

REGIME_ORDER = ["STRONG BUY", "ACCUMULATE", "HOLD", "REDUCE", "EXIT"]
HORIZONS     = (30, 60, 90)


def load_data() -> pd.DataFrame:
    """Merge signals with ENA price from master dataset."""
    signals = pd.read_csv(
        os.path.join(DATA_DIR, "signals.csv"), index_col=0, parse_dates=True
    )
    master = pd.read_csv(
        os.path.join(DATA_DIR, "master_dataset.csv"), index_col=0, parse_dates=True
    )
    df = signals.join(master[["ena_price"]], how="left")
    df = df.dropna(subset=["composite", "ena_price"]).sort_index()
    return df.reset_index().rename(columns={"index": "date"})


def add_forward_returns(df: pd.DataFrame) -> pd.DataFrame:
    for h in HORIZONS:
        df[f"fwd_{h}d_ret"] = df["ena_price"].shift(-h) / df["ena_price"] - 1
    return df


def regime_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for regime in REGIME_ORDER:
        sub = df[df["recommendation"] == regime]
        row = {"Regime": regime, "Days": len(sub)}
        for h in HORIZONS:
            col = f"fwd_{h}d_ret"
            valid = sub[col].dropna()
            row[f"Avg_{h}d"]  = valid.mean()         if len(valid) else float("nan")
            row[f"Win_{h}d"]  = (valid > 0).mean()   if len(valid) else float("nan")
            row[f"N_{h}d"]    = len(valid)
        rows.append(row)
    return pd.DataFrame(rows)


def episode_table(df: pd.DataFrame) -> pd.DataFrame:
    """First day of each consecutive run where composite > 0.3."""
    df = df.copy()
    df["is_bullish"]    = df["composite"] > 0.3
    df["episode_start"] = df["is_bullish"] & (~df["is_bullish"].shift(1).fillna(False))
    cols = ["date", "composite", "recommendation", "ena_price",
            "fwd_30d_ret", "fwd_60d_ret", "fwd_90d_ret"]
    return df[df["episode_start"]][cols].copy()


def print_report(df: pd.DataFrame, summary: pd.DataFrame,
                 episodes: pd.DataFrame) -> None:

    print("\n" + "=" * 68)
    print("  ENA COMPOSITE SIGNAL — BACKTEST REPORT")
    print(f"  Dataset : {df['date'].min().date()} to {df['date'].max().date()}")
    print(f"  Days    : {len(df)}")
    print("=" * 68)

    print("\n── Average Forward Returns by Signal Regime ─────────────────────")
    print(f"  {'Regime':<14} {'Days':>5}  {'30d Avg':>8}  {'60d Avg':>8}"
          f"  {'90d Avg':>8}  {'30d Win%':>9}  {'90d Win%':>9}")
    print("  " + "-" * 66)
    for _, row in summary.iterrows():
        print(
            f"  {row['Regime']:<14} {int(row['Days']):>5}"
            f"  {row['Avg_30d']:>+8.1%}  {row['Avg_60d']:>+8.1%}"
            f"  {row['Avg_90d']:>+8.1%}  {row['Win_30d']:>8.0%}"
            f"   {row['Win_90d']:>8.0%}"
        )

    print("\n── Current Signal State ──────────────────────────────────────────")
    latest = df.iloc[-1]
    for col, label in [
        ("signal_funding",   "Funding Signal  "),
        ("signal_supply",    "Supply Signal   "),
        ("signal_valuation", "Valuation Signal"),
        ("composite",        "Composite       "),
    ]:
        val = latest.get(col, float("nan"))
        print(f"  {label}: {val:+.3f}")
    print(f"  Recommendation  : {latest.get('recommendation', 'N/A')}")
    print(f"  Date            : {latest['date'].date()}")
    print(f"  ENA Price       : ${latest['ena_price']:.4f}")

    print("\n── Historical Bullish Episode Entry Points ───────────────────────")
    print(f"  {'Date':<12} {'Composite':>10} {'Rec':>12} {'Price':>8}"
          f"  {'30d':>8}  {'60d':>8}  {'90d':>8}")
    print("  " + "-" * 72)
    for _, r in episodes.iterrows():
        fmt = lambda v: f"{v:>+8.1%}" if pd.notna(v) else "       n/a"
        print(
            f"  {str(r['date'].date()):<12} {r['composite']:>+10.3f}"
            f" {r['recommendation']:>12} ${r['ena_price']:>6.4f}"
            f"  {fmt(r['fwd_30d_ret'])}  {fmt(r['fwd_60d_ret'])}"
            f"  {fmt(r['fwd_90d_ret'])}"
        )

    print("\n" + "=" * 68)


def main():
    df       = load_data()
    df       = add_forward_returns(df)
    summary  = regime_summary(df)
    episodes = episode_table(df)

    print_report(df, summary, episodes)

    out_path = os.path.join(DATA_DIR, "backtest_results.csv")
    df.to_csv(out_path, index=False)
    print(f"\nSaved backtest results to {out_path}")


if __name__ == "__main__":
    main()
