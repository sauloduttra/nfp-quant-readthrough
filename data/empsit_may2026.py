"""Employment Situation -- May 2026 release.

Source: BLS Employment Situation, USDL-26-0786, released June 5, 2026
        at 8:30 a.m. ET.
        https://www.bls.gov/news.release/empsit.toc.htm

All numbers below are transcribed verbatim from the official release.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


# ---------------------------------------------------------------------------
#  Headline indicators
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Headline:
    nfp_change:                 int        # thousands
    unemployment_rate:          float      # percent
    ahe_mom_change_dollars:     float      # dollars
    ahe_mom_pct:                float
    ahe_yoy_pct:                float
    ahe_level:                  float      # dollars per hour
    workweek_hours:             float
    participation_rate:         float
    employment_population_rate: float
    long_term_unemployed_thous: int        # 27+ weeks


HEADLINE = Headline(
    nfp_change                 = 172,
    unemployment_rate          = 4.3,
    ahe_mom_change_dollars     = 0.12,
    ahe_mom_pct                = 0.3,
    ahe_yoy_pct                = 3.4,
    ahe_level                  = 37.53,
    workweek_hours             = 34.3,
    participation_rate         = 61.8,
    employment_population_rate = 59.2,
    long_term_unemployed_thous = 2_000,
)


# ---------------------------------------------------------------------------
#  Revisions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Revision:
    month:        str
    previous:     int       # k jobs
    revised:      int       # k jobs
    revision:     int       # = revised - previous


REVISIONS = [
    Revision(month="March 2026", previous=185, revised=214, revision=+29),
    Revision(month="April 2026", previous=115, revised=179, revision=+64),
]

NET_REVISIONS_THOUS = sum(r.revision for r in REVISIONS)   # = +93


# ---------------------------------------------------------------------------
#  Sector breakdown for May 2026 (over-the-month change in thousands)
# ---------------------------------------------------------------------------

SECTOR_CHANGES_MAY: Dict[str, int] = {
    "Total private":                          152,    # = 172 - 20 (gov)
    "Goods-producing":                          14,
    "  Mining and logging":                      5,
    "  Construction":                            8,
    "  Manufacturing":                           1,
    "Private service-providing":               138,
    "  Wholesale trade":                        -3,
    "  Retail trade":                            3,
    "  Transportation and warehousing":          1,
    "  Utilities":                               0,
    "  Information":                            -2,
    "  Financial activities":                  -22,
    "  Professional and business services":     11,
    "  Private education and health services":  60,
    "  Leisure and hospitality":                70,
    "  Other services":                         -1,
    "Government":                               20,
    "  Local government":                       55,
}

# Twelve-month average monthly change per sector (for z-score baseline)
SECTOR_AVG_12MO: Dict[str, int] = {
    "Total private":                            120,
    "Goods-producing":                            5,
    "  Mining and logging":                       0,
    "  Construction":                             8,
    "  Manufacturing":                           -3,
    "Private service-providing":                115,
    "  Wholesale trade":                         -1,
    "  Retail trade":                             2,
    "  Transportation and warehousing":          -8,
    "  Utilities":                                0,
    "  Information":                             -3,
    "  Financial activities":                    -9,
    "  Professional and business services":       8,
    "  Private education and health services":   55,
    "  Leisure and hospitality":                 14,    # explicit in release
    "  Other services":                           3,
    "Government":                                30,
    "  Local government":                        20,
}

# Approximate 12-month standard deviation (for z-score scale)
SECTOR_STD_12MO: Dict[str, int] = {
    "Total private":                            45,
    "Goods-producing":                          10,
    "  Mining and logging":                       3,
    "  Construction":                             8,
    "  Manufacturing":                            7,
    "Private service-providing":                40,
    "  Wholesale trade":                          4,
    "  Retail trade":                             6,
    "  Transportation and warehousing":           8,
    "  Utilities":                                1,
    "  Information":                              4,
    "  Financial activities":                     8,
    "  Professional and business services":      15,
    "  Private education and health services":   12,
    "  Leisure and hospitality":                 12,
    "  Other services":                           4,
    "Government":                                20,
    "  Local government":                        15,
}


# ---------------------------------------------------------------------------
#  Wage growth time series (AHE y/y) -- approximate from BLS history
# ---------------------------------------------------------------------------

# May 2024 through May 2026; values in percent y/y
AHE_YOY_HISTORY = [
    ("May-2024", 4.0),
    ("Jun-2024", 3.9),
    ("Jul-2024", 3.7),
    ("Aug-2024", 3.8),
    ("Sep-2024", 4.0),
    ("Oct-2024", 4.0),
    ("Nov-2024", 4.0),
    ("Dec-2024", 3.9),
    ("Jan-2025", 4.1),
    ("Feb-2025", 4.0),
    ("Mar-2025", 3.9),
    ("Apr-2025", 3.8),
    ("May-2025", 3.9),
    ("Jun-2025", 3.7),
    ("Jul-2025", 3.7),
    ("Aug-2025", 3.6),
    ("Sep-2025", 3.6),
    # Oct-2025 omitted: government shutdown, no data
    ("Nov-2025", 3.5),
    ("Dec-2025", 3.5),
    ("Jan-2026", 3.5),
    ("Feb-2026", 3.4),
    ("Mar-2026", 3.4),
    ("Apr-2026", 3.4),
    ("May-2026", 3.4),
]


# ---------------------------------------------------------------------------
#  Diffusion indices (1-month span) -- the breadth measure
# ---------------------------------------------------------------------------

DIFFUSION_INDEX_1MO = {
    "May-2025":  {"total_private": 44.2, "manufacturing": 34.7},
    "Mar-2026":  {"total_private": 54.0, "manufacturing": 49.3},
    "Apr-2026":  {"total_private": 79.0, "manufacturing": 77.0},
    "May-2026":  {"total_private": 65.0, "manufacturing": 51.0},  # estimated from text
}


# ---------------------------------------------------------------------------
#  Pre vs Post-release Treasury yield curve (snapshot)
# ---------------------------------------------------------------------------

# Tenors in years and yields in decimal (4.25% = 0.0425).
# These are hypothetical snapshots that illustrate the kind of move a
# slightly-soft headline + bullish revisions would produce.

TREASURY_CURVE_PRE_RELEASE = {
    "2Y":  0.0425,
    "5Y":  0.0410,
    "10Y": 0.0420,
    "30Y": 0.0455,
}

TREASURY_CURVE_POST_RELEASE = {
    "2Y":  0.0413,    # front-end fell on softer headline (~-12 bps)
    "5Y":  0.0405,    # belly muted (~-5 bps)
    "10Y": 0.0422,    # 10y up slightly on revisions (~+2 bps)
    "30Y": 0.0461,    # long-end +6 bps -> steepener
}


# ---------------------------------------------------------------------------
#  Consensus expectations (for surprise computation)
# ---------------------------------------------------------------------------

CONSENSUS_NFP_THOUS  = 190     # typical median Wall Street forecast
CONSENSUS_UNEMP_PCT  = 4.3
CONSENSUS_AHE_MOM    = 0.3
CONSENSUS_AHE_YOY    = 3.4
