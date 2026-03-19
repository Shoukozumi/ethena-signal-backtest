# ethena-signal-backtest

Companion codebase to the [FranklinDAO Ethena Investment Research](https://github.com/FranklinDAO) report on ENA.

This repo implements the **ENA Composite Entry/Exit Signal** described in the report's Appendix (Technical Note: Composite Signal Methodology & Backtesting). It is self-contained: bring your own `master_dataset.csv` or use the included sample data to reproduce the signal and backtesting results.

---

## What This Is

The composite signal combines three independently normalized market indicators into a single score in `[-1, +1]`. It is designed to identify regimes where ENA offers a constructive risk/reward entry, based on:

1. **Funding Rate Regime** — are perpetual funding rates elevated (= high protocol revenue)?
2. **Supply Momentum** — is USDe supply expanding (= yield attracting inflows)?
3. **Valuation** — is ENA cheap relative to its revenue (P/S < 10x)?

Each sub-signal is min-max normalized to `[-1, +1]`. The composite is their equal-weight average.

---

## Data Flow

### End-to-End Pipeline

```mermaid
flowchart TD
    A[("Raw Market Data\n─────────────\nFunding rates · ETH/BTC prices\nUSDe supply · ENA price\nProtocol revenue")]
    B[["master_dataset.csv\n─────────────────\nOne row per day"]]
    C["signals/compute.py"]
    D[["signals.csv\n──────────\nPer-signal scores\n+ composite\n+ recommendation"]]
    E["signals/backtest.py"]
    F[["backtest_results.csv\n────────────────────\nForward returns merged\nwith signal regime"]]
    G[/"Printed Report\n──────────────\nRegime avg returns\nEpisode entry table\nCurrent signal state"/]

    A --> B
    B --> C
    C --> D
    D --> E
    B --> E
    E --> F
    E --> G
```

### Signal Computation Detail

```mermaid
flowchart LR
    subgraph inputs["Inputs (from master_dataset.csv)"]
        I1["funding_zscore\n30-day rolling z-score"]
        I2["usde_30d_growth\n30-day supply % change"]
        I3["p_s\nFully diluted P/S ratio"]
    end

    subgraph normalize["Normalize each to [-1, +1]"]
        N1["Signal 1: Funding\nbull > +1.0  ·  bear < -0.5\nclip → scale → [-1,+1]"]
        N2["Signal 2: Supply\nbull > +5%  ·  bear < -10%\nclip → scale → [-1,+1]"]
        N3["Signal 3: Valuation\nbull < 10x  ·  bear > 30x\ninverted: low P/S = +1"]
    end

    subgraph composite["Composite"]
        C["Equal-weight mean\n(signal_1 + signal_2 + signal_3) / 3"]
    end

    subgraph rec["Recommendation"]
        R1["> +0.60 → STRONG BUY"]
        R2["+0.30 to +0.60 → ACCUMULATE"]
        R3["-0.30 to +0.30 → HOLD"]
        R4["-0.60 to -0.30 → REDUCE"]
        R5["< -0.60 → EXIT"]
    end

    I1 --> N1
    I2 --> N2
    I3 --> N3
    N1 --> C
    N2 --> C
    N3 --> C
    C --> R1
    C --> R2
    C --> R3
    C --> R4
    C --> R5
```

### Backtesting Logic

```mermaid
flowchart TD
    A["backtest_results.csv\n(signals merged with ENA price)"]
    B{"For each trading day\ncompute forward returns"}
    C["30-day forward return\nena_price[t+30] / ena_price[t] - 1"]
    D["60-day forward return"]
    E["90-day forward return"]
    F["Group by recommendation regime"]
    G["Avg return · win rate · episode entry table"]

    A --> B
    B --> C
    B --> D
    B --> E
    C --> F
    D --> F
    E --> F
    F --> G
```

---

## Repo Structure

```
ethena-signal-backtest/
├── README.md
├── requirements.txt
├── signals/
│   ├── __init__.py
│   ├── compute.py        # signal computation (input: master_dataset.csv)
│   └── backtest.py       # forward return analysis (input: signals.csv)
└── data/
    ├── master_dataset.csv     # daily market data (715 rows, Apr 2024–Mar 2026)
    ├── signals.csv            # computed signal scores (output of compute.py)
    └── backtest_results.csv   # merged signal + forward returns (output of backtest.py)
```

---

## Quickstart

```bash
git clone https://github.com/<your-handle>/ethena-signal-backtest
cd ethena-signal-backtest
pip install -r requirements.txt

# Recompute signals from market data
python -m signals.compute

# Run backtest and print regime performance table
python -m signals.backtest
```

---

## Key Results (715 days, Apr 2024 – Mar 2026)

| Regime | Days | Avg 30d | Avg 60d | Avg 90d | 90d Win% |
|---|---|---|---|---|---|
| STRONG BUY | 55 | -5.7% | **+13.2%** | **+9.4%** | 31% |
| ACCUMULATE | 97 | -9.9% | -13.2% | -18.5% | 22% |
| HOLD | 282 | -1.3% | -8.4% | -19.9% | 20% |
| REDUCE | 194 | -1.5% | +8.2% | +34.3% | 35% |
| EXIT | 87 | +8.9% | +37.7% | **+70.0%** | 70% |

The signal's two validated entry episodes (Oct 2024, Jun 2025) both preceded major ENA recoveries (+133%/+161% and +166%/+149% at 60d/90d). See the [full backtesting methodology](https://github.com/<your-handle>/ethena-signal-backtest#backtesting-logic) and the research report appendix for interpretation and caveats.

---

## Signal Parameters

| Signal | Bullish Threshold | Bearish Threshold | Current (Mar 18, 2026) |
|---|---|---|---|
| Funding z-score | > +1.0 | < -0.5 | **+2.57 → +1.00** |
| USDe 30d supply Δ | > +5%/mo | < -10%/mo | **-6.6% → -0.55** |
| ENA P/S (FDV) | < 10x | > 30x | **8.1x → +1.00** |
| **Composite** | > +0.30: Accumulate | < -0.30: Reduce | **+0.48 → ACCUMULATE** |

---

## Data Schema

**`master_dataset.csv`** — one row per calendar day:

| Column | Description |
|---|---|
| `funding_zscore` | 30-day rolling z-score of avg. 8-hour ETH/BTC perp funding rate |
| `usde_30d_growth` | 30-day percentage change in USDe supply |
| `ena_price` | ENA closing price (USD) |
| `p_s` | ENA fully diluted P/S ratio (FDV ÷ annualized protocol revenue) |
| `annualized_revenue` | Ethena protocol annualized revenue run-rate (USD) |
| `usde_supply` | USDe total supply (USD) |
| `btc_price`, `btc_30d_delta`, `btc_90d_delta` | BTC price and return metrics |

**`signals.csv`** — output of `compute.py`:

| Column | Description |
|---|---|
| `signal_funding` | Funding regime score in [-1, +1] |
| `signal_supply` | Supply momentum score in [-1, +1] |
| `signal_valuation` | Valuation score in [-1, +1] |
| `composite` | Equal-weight mean of the three signals |
| `recommendation` | STRONG BUY / ACCUMULATE / HOLD / REDUCE / EXIT |

---

## Caveats

- The composite is a **regime identification tool**, not a timing instrument. It does not predict the exact day of price inflections.
- Aggregate ACCUMULATE averages are dragged negative by a sustained 2024-2025 drawdown where "cheap" valuation did not prevent further price declines. The signal works best when all three sub-signals converge (STRONG BUY regime).
- The EXIT regime shows high positive forward returns due to mean-reversion from oversold bottoms, not because EXIT is a buy signal.
- P/S calculations use **fully diluted valuation (FDV = total supply × price)**, consistent with standard DeFi governance token analysis.

---

## License

MIT
