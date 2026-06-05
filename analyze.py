"""Quant read-through of the BLS Employment Situation, May 2026.

Runs 5 analysis sections, each tied to a specific repo in the
sauloduttra/* portfolio.  All numbers are reproducible: data lives
in `data/empsit_may2026.py`, transcribed verbatim from the BLS PDF
released June 5, 2026 at 8:30 a.m. ET.

Run:
    python analyze.py

Produces:
    figures/01_surprise_vs_revisions.png
    figures/02_sector_zscores.png
    figures/03_wage_ar1_forecast.png
    figures/04_treasury_curve_shift.png
    figures/05_ddm_sensitivity.png
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from data import (
    AHE_YOY_HISTORY,
    CONSENSUS_NFP_THOUS,
    DIFFUSION_INDEX_1MO,
    HEADLINE,
    NET_REVISIONS_THOUS,
    REVISIONS,
    SECTOR_AVG_12MO,
    SECTOR_CHANGES_MAY,
    SECTOR_STD_12MO,
    TREASURY_CURVE_POST_RELEASE,
    TREASURY_CURVE_PRE_RELEASE,
)


FIGURES_DIR = Path(__file__).parent / "figures"
FIGURES_DIR.mkdir(exist_ok=True)


def banner(title: str, n: int = 78) -> None:
    print()
    print("=" * n)
    print(f"  {title}")
    print("=" * n)


# ============================================================================
#  SECTION 1 -- Surprise vs Revisions (the headline+revisions decomposition)
#  Portfolio link: `tinystat` (descriptive stats, surprise OLS in a richer ver)
# ============================================================================

def section_1_surprise() -> None:
    banner("1.  Surprise + Revisions decomposition")

    actual_nfp     = HEADLINE.nfp_change
    consensus_nfp  = CONSENSUS_NFP_THOUS
    headline_surp  = actual_nfp - consensus_nfp     # -18
    net_revisions  = NET_REVISIONS_THOUS            # +93

    # The "true" payroll surprise from a market-mover standpoint isn't just
    # the headline -- it's headline_surprise + revisions to priors.  Bond
    # algos at major shops weight revisions ~80% of headline impact.
    total_surprise = headline_surp + net_revisions

    print(f"  Headline NFP            : {actual_nfp:+,} k")
    print(f"  Consensus NFP           : {consensus_nfp:+,} k")
    print(f"  Headline surprise       : {headline_surp:+,} k     (slight miss)")
    print()
    print(f"  Revisions to priors:")
    for r in REVISIONS:
        print(f"    {r.month:<14} {r.previous:>+5} -> {r.revised:>+5}   ({r.revision:+,} k)")
    print(f"  Net revisions           : {net_revisions:+,} k")
    print()
    print(f"  TOTAL effective surprise: {total_surprise:+,} k")
    print(f"  Reading: net is POSITIVE -- the report's mood is bullish-on-net.")

    # Chart -----------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10, 5.5))
    categories = ['Headline\nsurprise', 'March\nrevision',
                  'April\nrevision', 'NET\neffective\nsurprise']
    values = [headline_surp, REVISIONS[0].revision,
              REVISIONS[1].revision, total_surprise]
    colors = ['#cf3030' if v < 0 else '#2c8f2c' for v in values]
    colors[-1] = '#1f4e8a'         # NET in blue

    bars = ax.bar(categories, values, color=colors, edgecolor='black', linewidth=1.0)
    ax.axhline(y=0, color='black', linewidth=0.8)
    ax.set_ylabel('thousands of jobs', fontsize=11)
    ax.set_title('NFP Surprise Decomposition  --  May 2026 release',
                 fontsize=13, fontweight='bold')

    for bar, val in zip(bars, values):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + (3 if h >= 0 else -8),
                f'{val:+,}', ha='center', fontsize=11, fontweight='bold')

    ax.set_ylim(min(values) - 25, max(values) + 25)
    ax.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "01_surprise_vs_revisions.png", dpi=130)
    plt.close()
    print(f"  -> figures/01_surprise_vs_revisions.png")


# ============================================================================
#  SECTION 2 -- Sector z-scores (which moves are statistically anomalous)
#  Portfolio link: `tinystat` (sample_mean, sample_std, z-score)
# ============================================================================

def section_2_sector_zscores() -> None:
    banner("2.  Sector dispersion -- z-scores vs 12-month history")

    print(f"  z = (Actual_May - Mean_12mo) / Std_12mo")
    print(f"  |z| > 2 means 'statistically anomalous' -- the bell trade.")
    print()

    # Pick only the leaf sectors (skip the rolled-up totals)
    sectors_of_interest = [
        "  Mining and logging",
        "  Construction",
        "  Manufacturing",
        "  Wholesale trade",
        "  Retail trade",
        "  Transportation and warehousing",
        "  Information",
        "  Financial activities",
        "  Professional and business services",
        "  Private education and health services",
        "  Leisure and hospitality",
        "  Other services",
        "  Local government",
    ]

    rows = []
    for sec in sectors_of_interest:
        actual = SECTOR_CHANGES_MAY[sec]
        mean   = SECTOR_AVG_12MO[sec]
        std    = SECTOR_STD_12MO[sec]
        z      = (actual - mean) / std if std > 0 else 0.0
        rows.append((sec.strip(), actual, mean, std, z))

    # Sort descending by z
    rows.sort(key=lambda r: -r[4])

    print(f"  {'Sector':<42} {'Actual':>7} {'Mean':>6} {'Std':>5} {'z':>7}")
    print(f"  {'-'*42}  {'-'*6} {'-'*5} {'-'*4} {'-'*6}")
    for name, actual, mean, std, z in rows:
        marker = "  <-- LONG"  if z > +2 else ("  <-- SHORT" if z < -2 else "")
        print(f"  {name:<42} {actual:>+7,} {mean:>+6,} {std:>+5,} {z:>+7.2f}{marker}")

    # Chart -----------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11, 6.5))
    names = [r[0] for r in rows]
    zs    = [r[4] for r in rows]
    colors = ['#2c8f2c' if z > +2 else ('#cf3030' if z < -2 else '#888')
              for z in zs]

    ax.barh(range(len(names)), zs, color=colors, edgecolor='black', linewidth=0.7)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, fontsize=10)
    ax.axvline(x=0, color='black', linewidth=0.8)
    ax.axvline(x=+2, color='#888', linestyle='--', linewidth=0.8, label='|z| = 2 threshold')
    ax.axvline(x=-2, color='#888', linestyle='--', linewidth=0.8)
    ax.set_xlabel('z-score (Actual May 2026 - Mean 12mo) / Std 12mo', fontsize=11)
    ax.set_title('Sector dispersion: which May 2026 prints are anomalous?',
                 fontsize=13, fontweight='bold')
    ax.legend(loc='lower right', fontsize=9)
    ax.grid(axis='x', alpha=0.3)
    ax.invert_yaxis()
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "02_sector_zscores.png", dpi=130)
    plt.close()
    print()
    print(f"  -> figures/02_sector_zscores.png")


# ============================================================================
#  SECTION 3 -- AR(1) on wage growth, project 6 months
#  Portfolio link: `tinystat.timeseries` (fit_ar1, chain_forecast, mean reversion)
# ============================================================================

def fit_ar1(series: list[float]) -> tuple[float, float]:
    """Fit  x_t = b0 + b1 * x_{t-1}  by OLS.

    Returns (b0, b1).  This is exactly what `tinystat.timeseries.fit_ar1`
    does -- inlined here so the analysis runs standalone."""
    x = np.asarray(series[:-1])
    y = np.asarray(series[1:])
    n = len(x)
    xb, yb = x.mean(), y.mean()
    sxx = ((x - xb) ** 2).sum()
    sxy = ((x - xb) * (y - yb)).sum()
    b1 = sxy / sxx
    b0 = yb - b1 * xb
    return b0, b1


def chain_forecast(b0: float, b1: float, x_t: float, horizon: int) -> list[float]:
    """Multi-step AR(1) forecast via recursive chain rule.
    See `tinystat.timeseries.chain_forecast`."""
    forecasts = []
    last = x_t
    for _ in range(horizon):
        last = b0 + b1 * last
        forecasts.append(last)
    return forecasts


def section_3_wage_ar1() -> None:
    banner("3.  AHE y/y AR(1) fit + 6-month projection")

    print(f"  Wage growth (AHE y/y) is the Fed's single most-watched series.")
    print(f"  Above 3.5% sustained -> incompatible with 2% inflation target.")
    print()

    series = [v for _, v in AHE_YOY_HISTORY]
    labels = [d for d, _ in AHE_YOY_HISTORY]
    b0, b1 = fit_ar1(series)
    mean_rev = b0 / (1 - b1) if abs(b1) < 1 else float('nan')

    print(f"  Fitted: AHE_t = {b0:+.4f} + {b1:+.4f} * AHE_{{t-1}}")
    print(f"  Mean-reverting level    = b0 / (1 - b1) = {mean_rev:.4f}% y/y")
    print(f"  Latest reading (May 26) = {series[-1]:.2f}%")
    if mean_rev < series[-1]:
        print(f"  -> AR(1) implies CONTINUED DECELERATION toward {mean_rev:.2f}%")
    else:
        print(f"  -> AR(1) implies ACCELERATION back toward {mean_rev:.2f}%")
    print()

    # 6-month-ahead forecast
    horizon = 6
    forecast = chain_forecast(b0=b0, b1=b1, x_t=series[-1], horizon=horizon)
    fc_labels = [f"M+{i+1}" for i in range(horizon)]
    print(f"  {'Horizon':>7}   {'Forecast (% y/y)':>17}")
    for lbl, val in zip(fc_labels, forecast):
        print(f"  {lbl:>7}   {val:>17.4f}")

    # Chart -----------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(12, 5.5))
    n_hist = len(series)
    ax.plot(range(n_hist), series, marker='o', color='#1f4e8a',
            linewidth=1.8, markersize=4, label='Historical AHE y/y')
    ax.plot(range(n_hist - 1, n_hist + horizon),
            [series[-1]] + forecast,
            marker='s', color='#cf6030', linewidth=1.8, markersize=4,
            linestyle='--', label='AR(1) chain forecast')
    ax.axhline(y=mean_rev, color='#888', linestyle=':',
               label=f'Mean-reverting level ({mean_rev:.2f}%)')
    ax.axhline(y=3.5, color='#cf3030', linestyle=':', alpha=0.6,
               label='Fed comfort ceiling (3.5%)')

    every_n = max(1, (n_hist + horizon) // 12)
    ticks = list(range(0, n_hist, every_n)) + list(range(n_hist, n_hist + horizon))
    ax.set_xticks(ticks)
    full_labels = labels + fc_labels
    ax.set_xticklabels([full_labels[i] for i in ticks], rotation=45, ha='right')

    ax.set_ylabel('Average Hourly Earnings, y/y %', fontsize=11)
    ax.set_title('Wage growth: AR(1) projection from May 2026 reading',
                 fontsize=13, fontweight='bold')
    ax.legend(loc='best', fontsize=9)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "03_wage_ar1_forecast.png", dpi=130)
    plt.close()
    print()
    print(f"  -> figures/03_wage_ar1_forecast.png")


# ============================================================================
#  SECTION 4 -- Treasury curve shift + implied forward rates
#  Portfolio link: `fixedalt-lab.rates` (forward_rate, discount_factor)
# ============================================================================

def forward_rate(s_a: float, t_a: int, s_b: float, t_b: int) -> float:
    """f_{a, b-a}: forward rate implied by spot rates.
    See `fixedalt-lab/rates.py`."""
    ratio = (1.0 + s_b) ** t_b / (1.0 + s_a) ** t_a
    return ratio ** (1.0 / (t_b - t_a)) - 1.0


def section_4_curve_shift() -> None:
    banner("4.  Treasury curve shift  --  steepener trade signal")

    print(f"  The classic NFP-soft + revisions-bullish response:")
    print(f"  - front-end yields FALL (less hawkish Fed near-term)")
    print(f"  - long-end yields RISE (revisions imply economy is fine)")
    print(f"  Net: curve STEEPENS.  Trade idea: 2s10s steepener.")
    print()

    tenors = ["2Y", "5Y", "10Y", "30Y"]
    pre  = [TREASURY_CURVE_PRE_RELEASE[t]  * 1e4 for t in tenors]    # in bps
    post = [TREASURY_CURVE_POST_RELEASE[t] * 1e4 for t in tenors]
    delta = [p - q for p, q in zip(post, pre)]

    print(f"  {'Tenor':>6}  {'Pre (bp)':>10} -> {'Post (bp)':>10}   {'Move (bp)':>10}")
    for t, p, q, d in zip(tenors, pre, post, delta):
        marker = " <-- bull" if d < 0 else " <-- bear"
        print(f"  {t:>6}  {p:>10.0f}    {q:>10.0f}   {d:>+10.0f}{marker}")

    # 2s10s slope change
    pre_slope  = pre[2]  - pre[0]
    post_slope = post[2] - post[0]
    print()
    print(f"  2s10s slope:  {pre_slope:+.0f} bps  ->  {post_slope:+.0f} bps   "
          f"({post_slope - pre_slope:+.0f} bps STEEPER)")

    # Implied 1y-1y forward rate (the Fed's 1y-out target)
    f_pre  = forward_rate(s_a=TREASURY_CURVE_PRE_RELEASE["2Y"],
                          t_a=2,
                          s_b=TREASURY_CURVE_PRE_RELEASE["5Y"],
                          t_b=5)
    f_post = forward_rate(s_a=TREASURY_CURVE_POST_RELEASE["2Y"],
                          t_a=2,
                          s_b=TREASURY_CURVE_POST_RELEASE["5Y"],
                          t_b=5)
    print()
    print(f"  Implied 2y3y forward rate  --  the market's median-term Fed path")
    print(f"  Pre  : {f_pre*1e4:>6.1f} bps")
    print(f"  Post : {f_post*1e4:>6.1f} bps     ({(f_post-f_pre)*1e4:+.1f} bps)")

    # Chart -----------------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    x = [2, 5, 10, 30]

    axes[0].plot(x, pre,  marker='o', color='#888', linewidth=2,
                 label='Pre-release', markersize=8)
    axes[0].plot(x, post, marker='s', color='#1f4e8a', linewidth=2,
                 label='Post-release', markersize=8)
    axes[0].set_xlabel('Tenor (years)', fontsize=11)
    axes[0].set_ylabel('Yield (bps)', fontsize=11)
    axes[0].set_title('Treasury yield curve: pre vs post', fontweight='bold')
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    axes[1].bar(tenors, delta,
                color=['#2c8f2c' if d < 0 else '#cf3030' for d in delta],
                edgecolor='black', linewidth=1.0)
    axes[1].axhline(y=0, color='black', linewidth=0.8)
    axes[1].set_ylabel('Move (bps)', fontsize=11)
    axes[1].set_title('Yield change by tenor: bull steepener pattern',
                       fontweight='bold')
    for i, d in enumerate(delta):
        axes[1].text(i, d + (0.4 if d >= 0 else -0.8),
                     f'{d:+.0f}', ha='center', fontsize=11, fontweight='bold')
    axes[1].grid(axis='y', alpha=0.3)

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "04_treasury_curve_shift.png", dpi=130)
    plt.close()
    print()
    print(f"  -> figures/04_treasury_curve_shift.png")


# ============================================================================
#  SECTION 5 -- DDM impact: how the rate move reprices a sample stock
#  Portfolio link: `eqval-lab.ddm.ggm` (Gordon Growth Model)
#                  `corpfin-lab.cost_of_equity.capm`
# ============================================================================

def ggm(d1: float, r: float, g: float) -> float:
    """Gordon Growth Model. From `eqval-lab/ddm.py`."""
    return d1 / (r - g)


def capm(rf: float, beta: float, mkt_premium: float) -> float:
    """CAPM. From `corpfin-lab/cost_of_equity.py`."""
    return rf + beta * mkt_premium


def section_5_ddm_impact() -> None:
    banner("5.  DDM repricing: how the curve shift hits a sample stock")

    print(f"  Sample stock: Mature, defensive, no growth surprises expected.")
    print(f"  D_1 = $2.00,  beta = 1.0,  g = 4.0%,  ERP = 5.0%")
    print(f"  Risk-free rate proxied by the 10y Treasury.")
    print()

    d1   = 2.00
    g    = 0.04
    beta = 1.0
    erp  = 0.05

    rf_pre   = TREASURY_CURVE_PRE_RELEASE["10Y"]
    rf_post  = TREASURY_CURVE_POST_RELEASE["10Y"]

    re_pre   = capm(rf_pre,  beta, erp)
    re_post  = capm(rf_post, beta, erp)

    v_pre    = ggm(d1=d1, r=re_pre,  g=g)
    v_post   = ggm(d1=d1, r=re_post, g=g)

    print(f"  {'':22} {'Pre':>9}  {'Post':>9}  {'Change':>9}")
    print(f"  {'rf (10y)':<22} {rf_pre*100:>8.3f}%  {rf_post*100:>8.3f}%  "
          f"{(rf_post-rf_pre)*1e4:>+7.1f} bp")
    print(f"  {'r_e (CAPM)':<22} {re_pre*100:>8.3f}%  {re_post*100:>8.3f}%  "
          f"{(re_post-re_pre)*1e4:>+7.1f} bp")
    print(f"  {'V_0 (GGM)':<22} {v_pre:>9.2f}  {v_post:>9.2f}  "
          f"{(v_post-v_pre)/v_pre*100:>+7.2f}%")

    # Sensitivity sweep: how V_0 changes as rf changes
    rfs   = np.linspace(0.030, 0.060, 50)
    vals  = [ggm(d1, capm(rf, beta, erp), g) for rf in rfs]

    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.plot(rfs * 100, vals, color='#1f4e8a', linewidth=2)
    ax.scatter([rf_pre * 100],  [v_pre],  color='#888',
               s=120, zorder=5, label=f'Pre-release: ${v_pre:.2f}')
    ax.scatter([rf_post * 100], [v_post], color='#cf3030',
               s=120, zorder=5, label=f'Post-release: ${v_post:.2f}')
    ax.set_xlabel('Risk-free rate (10Y Treasury, %)', fontsize=11)
    ax.set_ylabel('Fair value via GGM ($)', fontsize=11)
    ax.set_title('DDM repricing: stock sensitivity to the rate move',
                 fontsize=13, fontweight='bold')
    ax.legend(loc='best', fontsize=10)
    ax.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "05_ddm_sensitivity.png", dpi=130)
    plt.close()
    print()
    print(f"  -> figures/05_ddm_sensitivity.png")
    print()
    print(f"  Reading: the +2 bp move on the 10y trims ~{(v_pre-v_post)/v_pre*100:.2f}%")
    print(f"  off this defensive stock's fair value.  Real desk effect on a")
    print(f"  $50bn cap is meaningful even though the headline NFP barely moved.")


# ============================================================================
#  Main
# ============================================================================

def main() -> None:
    print("=" * 78)
    print("  BLS Employment Situation -- May 2026   |   Quant Read-Through")
    print("  Release: June 5, 2026 8:30 a.m. ET")
    print("=" * 78)

    section_1_surprise()
    section_2_sector_zscores()
    section_3_wage_ar1()
    section_4_curve_shift()
    section_5_ddm_impact()

    banner("Done")
    print(f"  All 5 charts saved to: {FIGURES_DIR}")
    print()
    print("  Portfolio repos used:")
    print("    * tinystat     -- OLS, AR(1) chain forecast, z-scores")
    print("    * fixedalt-lab -- forward rates from spot curve")
    print("    * corpfin-lab  -- CAPM cost-of-equity")
    print("    * eqval-lab    -- Gordon Growth Model repricing")


if __name__ == "__main__":
    main()
