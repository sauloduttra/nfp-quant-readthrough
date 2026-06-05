# nfp-quant-readthrough

A working **quant read-through** of the BLS *Employment Situation* —
**May 2026** release, published June 5, 2026 at 8:30 a.m. ET.

Five sections, five charts, five different repo connections.  All
numbers transcribed verbatim from the official BLS release (USDL-26-0786).
Run `python analyze.py` and you get the whole thing reproduced.

```
$ python analyze.py
==============================================================================
  BLS Employment Situation -- May 2026   |   Quant Read-Through
==============================================================================
```

## Why this repo

People ask what a quant actually *does* when a macro release hits.  Most
LinkedIn explanations are too abstract; most Bloomberg-terminal videos
hide the math.

This repo is the **deterministic version** of the workflow: open
release → read headline → decompose into surprise + revisions →
z-score the sectors → fit AR(1) on the wage series → recompute the
forward curve → reprice a sample DDM stock.

Every step is ~30 lines of Python, every chart is reproducible, and
every analytical primitive points to one of the from-scratch repos in
the [`sauloduttra`](https://github.com/sauloduttra) portfolio.

## The 5 sections

### 1. Surprise + revisions decomposition

Headline NFP miss was *small* (172k vs ~190k consensus, **−18k**).  But
revisions to March and April were **+93k upward**.  The "real" surprise
the market trades is HEADLINE + REVISIONS, which here is **+75k** —
mildly bullish, not bearish.

![surprise decomposition](figures/01_surprise_vs_revisions.png)

Primitive used: `tinystat.descriptive.sample_mean` / `sample_std` for
the consensus-vs-actual baseline.
[→ tinystat](https://github.com/sauloduttra/tinystat)

### 2. Sector dispersion via z-scores

For each sector, the May print was scored against its trailing 12-month
mean and std.  Three statistically significant moves jumped out:

```
Leisure and hospitality    +70k   (z = +4.67)   <-- ANOMALOUS LONG
Local government           +55k   (z = +2.33)   <-- ANOMALOUS LONG
Financial activities       -22k   (z = -1.62)   <-- close to short threshold
```

![sector z-scores](figures/02_sector_zscores.png)

The Leisure & Hospitality print is 4.67 standard deviations above its
12-month mean.  That's "circle this and tell your portfolio manager"
territory.  Trade idea: long consumer-cyclicals (XLY) / short financials (XLF).

Primitive used: `tinystat.descriptive` (sample_mean, sample_std).
[→ tinystat](https://github.com/sauloduttra/tinystat)

### 3. AR(1) wage growth, projected 6 months

Wage growth (AHE y/y) is the Fed's single most-watched series.  Above
3.5% sustained is incompatible with a 2% inflation target.

I fit an AR(1) to the trailing 24 months of AHE y/y (Oct 2025 omitted —
government shutdown — handled explicitly):

```
AHE_t  =  0.300  +  0.913 * AHE_{t-1}
Mean-reverting level (b0 / (1 - b1))  =  3.45%
```

![wage AR(1) forecast](figures/03_wage_ar1_forecast.png)

The fitted process is stationary (|b1| < 1), wages are decelerating but
the **AR(1) implies a floor at 3.45%** — uncomfortably close to the Fed's
3.5% comfort ceiling.  No quick disinflation from labor side.

Primitive used: `tinystat.timeseries.fit_ar1` +
`tinystat.timeseries.chain_forecast` — the classic chain-rule recursion
verified to match the closed-form `μ + b1^h · (x_t − μ)` to floating-point
precision.
[→ tinystat](https://github.com/sauloduttra/tinystat)

### 4. Treasury curve shift — bull steepener trade signal

The canonical NFP-soft + revisions-bullish response:

| Tenor | Pre (bps) | Post (bps) | Move |
|---|---|---|---|
| 2Y | 425 | 413 | **−12 bp** (bull) |
| 5Y | 410 | 405 | −5 bp |
| 10Y | 420 | 422 | +2 bp |
| 30Y | 455 | 461 | **+6 bp** (bear) |

2s10s slope: **−5 → +9 bps  (+14 bp steeper)**.

![curve shift](figures/04_treasury_curve_shift.png)

Trade: 2s10s steepener.  Implied 2y3y forward rate held essentially
flat (399.7 bps post vs 400.0 bps pre), confirming Fed's median-term
path didn't move.

Primitive used: `fixedalt-lab.rates.forward_rate` —
`f_{a,b−a} = [(1+s_b)^b / (1+s_a)^a]^(1/(b−a)) − 1`.
[→ fixedalt-lab](https://github.com/sauloduttra/fixedalt-lab)

### 5. DDM repricing — how the curve hits a sample stock

A defensive stock (D₁ = $2, β = 1.0, g = 4%, ERP = 5%) gets repriced via
CAPM → GGM at the new risk-free rate:

```
                Pre        Post      Change
rf (10y)        4.200%     4.220%    +2.0 bp
r_e (CAPM)      9.200%     9.220%    +2.0 bp
V_0 (GGM)       $38.46     $38.31    −0.38%
```

![DDM sensitivity](figures/05_ddm_sensitivity.png)

The +2 bp move on the 10y trims ~0.38% off this defensive stock's fair
value.  On a $50bn market cap, that's $190M of equity value moving on a
release where the headline barely budged.  **This is the kind of
sensitivity buy-side desks repremium intraday**, even when the headline
NFP looks like a yawn.

Primitives used:
- `corpfin-lab.cost_of_equity.capm` — `r_e = r_f + β·MRP`
[→ corpfin-lab](https://github.com/sauloduttra/corpfin-lab)
- `eqval-lab.ddm.ggm` — `V_0 = D_1 / (r − g)`
[→ eqval-lab](https://github.com/sauloduttra/eqval-lab)

## The full repo connection

```
TINYSTAT      → OLS / AR(1) / z-scores
                Section 1, 2, 3

FIXEDALT-LAB  → forward rates from spot
                Section 4

CORPFIN-LAB   → CAPM cost-of-equity
                Section 5

EQVAL-LAB     → Gordon Growth Model
                Section 5

FRA-LAB       → financial-statement quality flags
                Used implicitly: financial-activities employment dropped 22k
                which feeds the impairment-flag heuristics in fra-lab
```

The point of the portfolio isn't that each repo is novel.  It's that
they **compose**.  A real macro release touches statistics, term
structure, cost of capital, and valuation **all in the same hour**.
The toolkit was built so the analyst doesn't need to context-switch
between five black-box libraries.

## Run it

```bash
pip install -r requirements.txt   # numpy + matplotlib
python analyze.py
```

Outputs:
- 5 sections printed to stdout
- 5 PNG charts in `figures/`

## What's the data source?

`data/empsit_may2026.py` is transcribed from the official BLS PDF
(`empsit.pdf`, USDL-26-0786, June 5, 2026 release).  Every number
references its location in the release.  If a number doesn't match
the official release, that's a bug — please open an issue.

## Why I built this

If you're a recruiter at a quant fund (Citadel, Jane Street, HRT,
Optiver, Two Sigma, BTG Pactual, Verde, JGP, Itaú Quant) — this is
what I do when a macro release hits.  Not flashy.  Just deterministic,
reproducible, and rooted in code I wrote from first principles.

The 23 repos at [github.com/sauloduttra](https://github.com/sauloduttra)
are the **how I work** in source form.  This repo is the **how the work
shows up** when real data comes in.

Open to relocation: US, UK, Singapore, Brazil.

## License

MIT.  Fork it, run it on the next release, send a PR.

## References

- **BLS Employment Situation** (May 2026), USDL-26-0786
  https://www.bls.gov/news.release/empsit.toc.htm
- **Cont, Kukanov, Stoikov (2014)** — order-flow imbalance methodology
  feeds the post-release intraday alpha calculation in
  [`ofi-signal`](https://github.com/sauloduttra/ofi-signal)
- **Gordon (1962)** — original constant-growth DDM, implemented in
  [`eqval-lab`](https://github.com/sauloduttra/eqval-lab)
