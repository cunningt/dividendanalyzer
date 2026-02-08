# Claude Context File - Dividend Growth Stock Analysis Project

**Last Updated:** 2026-02-07 (Full audit and rewrite - v5)

## Project Overview

A **Comprehensive Dividend & Value Investing Analysis Tool** combining five investment methodologies:

1. **Dividend Triangle** - Growth quality scoring with consistency-adjusted weighting
2. **Ben Graham Intrinsic Value** - Earnings-based value investing (Graham Formula + Graham Number)
3. **Gordon Growth Model** - Dividend-based valuation
4. **Free Cash Flow Analysis** - Cash generation and dividend sustainability
5. **Merton Distance to Default** - Credit risk / solvency assessment

The project identifies quality dividend growth opportunities that are undervalued by multiple metrics, providing a "multi-lens" investment approach.

**Owner:** tcunning
**Directory:** `/Users/tcunning/dividends`
**Purpose:** Personal dividend investing research and portfolio screening

---

## Project Architecture

### Data Pipeline Flow

```
tickers.txt (243 stocks)
    |
stock_data_fetcher.py (Yahoo Finance API, 814 lines)
    |
stock_data.csv (39 columns x 243 rows)
    |
analyzer.py (Scoring engine, 1292 lines)
    |
Console Output (13 sections) + dividend_analysis.xlsx (12 sheets)
```

---

## Key Files

### 1. `stock_data_fetcher.py` (814 lines)

**Purpose:** Fetches financial data from Yahoo Finance and calculates intrinsic values, volatility, and credit risk metrics.

**Data Collected (39 metrics):**

| # | Column | Description |
|---|--------|-------------|
| 1 | `ticker` | Stock symbol |
| 2 | `current_price` | Current stock price ($) |
| 3 | `forward_dividend_yield` | Annualized dividend yield (%) |
| 4 | `annual_dividend` | Annual dividend amount ($) |
| 5 | `dividend_growth_1yr` | 1-year dividend growth (%) |
| 6 | `dividend_growth_5yr` | 5-year dividend CAGR (%) |
| 7 | `dividend_growth_std` | Std dev of annual dividend growth rates |
| 8 | `dividend_streak_years` | Consecutive years of dividend increases |
| 9 | `payout_ratio` | Dividends paid / Net income (%) |
| 10 | `debt_to_equity` | Total debt / Total equity ratio |
| 11 | `operating_cash_flow` | Cash from operations ($) |
| 12 | `capital_expenditures` | CapEx spending ($) |
| 13 | `free_cash_flow` | OCF - CapEx ($) |
| 14 | `fcf_per_share` | Free cash flow per share ($) |
| 15 | `fcf_dividend_coverage` | FCF / Dividends paid (x) |
| 16 | `revenue_growth_1yr` | 1-year revenue growth (%) |
| 17 | `revenue_growth_5yr` | 5-year revenue CAGR (%) |
| 18 | `eps_growth_1yr` | 1-year EPS growth (%) |
| 19 | `eps_growth_5yr` | 5-year EPS CAGR (%) |
| 20 | `eps_growth_std` | Std dev of annual EPS growth rates |
| 21 | `trailing_eps` | Trailing 12-month EPS ($) |
| 22 | `book_value_per_share` | Book value per share ($) |
| 23 | `beta` | Stock volatility vs market |
| 24 | `shares_outstanding` | Total shares outstanding |
| 25 | `shares_outstanding_change_1yr` | Share count change (%) |
| 26 | `repurchase_amount_latest` | Latest buyback amount ($) |
| 27 | `graham_intrinsic_value` | Fair value per Graham formula ($) |
| 28 | `graham_margin_of_safety_pct` | Discount to Graham value (%) |
| 29 | `price_to_book` | P/B ratio |
| 30 | `price_to_graham` | Current price / Graham value ratio |
| 31 | `gordon_intrinsic_value` | Fair value per Gordon model ($) |
| 32 | `gordon_margin_of_safety_pct` | Discount to Gordon value (%) |
| 33 | `price_to_gordon` | Current price / Gordon value ratio |
| 34 | `total_debt` | Total debt ($) |
| 35 | `short_term_debt` | Current/short-term debt ($) |
| 36 | `long_term_debt` | Long-term debt ($) |
| 37 | `market_cap` | Market capitalization ($) |
| 38 | `equity_volatility` | Annualized equity volatility (%) |
| 39 | `distance_to_default` | Merton Distance to Default score |

**Functions (12 total):**

| Function | Line | Description |
|----------|------|-------------|
| `read_tickers()` | 23 | Reads ticker list from file |
| `calculate_growth()` | 34 | Simple percentage growth |
| `calculate_cagr()` | 43 | Compound Annual Growth Rate |
| `calculate_graham_intrinsic_value()` | 52 | Ben Graham formula: V = [EPS x (8.5 + 2g) x 4.4] / Y |
| `calculate_gordon_growth_value()` | 85 | Gordon model: V = D1 / (r - g) |
| `calculate_equity_volatility()` | 122 | Annualized volatility from daily log returns |
| `calculate_distance_to_default()` | 150 | Merton DD: [ln(V/D) + (r - 0.5s^2)T] / (s*sqrt(T)) |
| `calculate_growth_consistency()` | 220 | Std dev of year-over-year growth rates |
| `calculate_dividend_streak()` | 256 | Consecutive years of dividend maintenance |
| `get_stock_data()` | 293 | Main data collection (fetches all 39 fields) |
| `write_to_csv()` | 724 | Exports to CSV |
| `main()` | 781 | CLI entry point |

**Key Constants:**
- `AAA_BOND_YIELD = 5.0` (line 20)
- Graham growth cap: 25%
- Gordon required return: 10%
- Distance to Default risk-free rate: 4.5%
- Rate limiting: 10-second delay between tickers

**Valuation Formulas:**

**Ben Graham:** `V = [EPS x (8.5 + 2g) x 4.4] / Y`
- g = 5-year EPS growth rate (capped at 25%, floored at 0%)
- Y = Current AAA bond yield (5.0%)

**Gordon Growth Model:** `V = D1 / (r - g)`
- D1 = D0 x (1 + g), r = 10%, only valid when r > g

**Merton Distance to Default:** `DD = [ln(V/D) + (r - 0.5s^2)T] / (s*sqrt(T))`
- V = Market Cap + Total Debt (asset value)
- D = Short-term debt + 0.5 x Long-term debt (default point)
- DD > 3.0 = very safe, DD < 1.0 = high risk
- Returns 10.0 for debt-free companies

**Usage:**
```bash
python stock_data_fetcher.py tickers.txt stock_data.csv
```
Takes ~40 minutes for 243 stocks (10s delay between each).

---

### 2. `analyzer.py` (1,292 lines)

**Purpose:** Analyzes and ranks stocks using multi-lens methodology. Single class `DividendAnalyzer`.

**Scoring Framework (Dividend Triangle):**

Weighted components (0-100 scale):
- **Dividend Growth** (25%) - Consistency-adjusted blend of 1yr/5yr growth
- **Earnings Growth** (20%) - EPS sustainability
- **Revenue Growth** (15%) - Business foundation
- **Dividend Yield** (15%) - Current income
- **Payout Safety** (15%) - Combines:
  - Payout Ratio (50%) - Lower is better
  - Debt-to-Equity (25%) - Lower is better
  - FCF Coverage (25%) - Higher is better
- **Sustainability** (10%) - Overall consistency

**Consistency-Adjusted Dividend Growth:**
The analyzer dynamically weights 1yr vs 5yr dividend growth based on their divergence:
- <5% difference: 50/50 blend
- 5-10%: 40/60 (favors 5yr)
- 10-15%: 30/70
- 15-25%: 20/80
- >25%: 10/90 (heavily penalizes erratic growth)

**Stock Classifications:**

| Classification | Criteria |
|---------------|----------|
| **Ideal Profile** | Yield 2-6%, Div Growth >4.5% (1yr AND 5yr), EPS/Revenue growth >0% (1yr AND 5yr), Payout <80% |
| **Holy Grail** | Ideal Profile AND Graham Number margin >=25% AND Gordon margin >=15% |
| **Graham Undervalued** | Graham Number margin >= 25% |
| **Gordon Undervalued** | Gordon margin >= 15% |
| **Dividend Aristocrat** | Dividend streak >= 25 years |
| **Dividend Champion** | Dividend streak >= 10 years |
| **High Growth** | 5yr dividend growth >= 10% |
| **Strong FCF** | FCF dividend coverage >= 2.0x |

**Graham Number** (calculated in analyzer): `sqrt(22.5 x EPS x Book Value)`
- Different from Graham Intrinsic Value in fetcher
- Used for Holy Grail qualification

**Percentile Rankings (Baseball Savant style):**
12 metrics ranked 0-100 with color gradients (blue/yellow/red):
- Dividend_Yield, Div_Growth_5yr, Div_Growth_Std (inverted), EPS_Growth_5yr, EPS_Growth_Std (inverted), Revenue_Growth_5yr, Payout_Ratio (inverted), Debt_to_Equity (inverted), Graham_Number_Margin, Gordon_Margin, Div_Streak_Years, Distance_to_Default
- Overall_Pctl = sum of all 12 (max 1200)

**Console Output (13 sections):**
1. Portfolio Overview (counts, averages, credit risk breakdown)
2. Holy Grail Stocks table
3. Top 10 by Total Score
4. Ben Graham Value Opportunities (20%+ Graham Number margin)
5. Gordon Growth Model Opportunities (15%+ margin)
6. Top Buyback Stocks (by buyback yield)
7. Strong FCF Coverage (2x+, top 15)
8. Credit Risk Analysis (Distance to Default, top 15)
9. Ideal Profile Stocks (top 15)
10. Dividend Aristocrats (25+ year streaks)
11. High Growth (10%+ div growth)
12. Percentile Rankings (top 10)
13. Key Insights (best score, yield, growth, Graham, Gordon, credit risk, payout)

**Excel Output (12 sheets):**
1. Full Ranking
2. Holy Grail (gold highlighting)
3. Graham Analysis
4. Gordon Analysis
5. Buyback Analysis (light green)
6. FCF Analysis (light blue)
7. Credit Risk (light green)
8. Dividend Aristocrats (gold/orange)
9. Ideal Profile (green)
10. High Growth
11. Percentile Rankings (color gradients)
12. Methodology (documentation)

**Key Methods:**

| Method | Line | Description |
|--------|------|-------------|
| `__init__()` | 20 | Load CSV, normalize columns, validate |
| `_normalize_columns()` | 35 | Remap 38 column names from fetcher format |
| `validate_data()` | 86 | Check required columns exist |
| `calculate_scores()` | 98 | Main scoring engine (Dividend Triangle + classifications) |
| `calculate_percentiles()` | 352 | Baseball Savant percentile rankings |
| `print_summary()` | 420 | Console output (13 sections) |
| `create_excel()` | 802 | Excel workbook creation (12 sheets) |
| `_create_sheet()` | 988 | Helper for consistent sheet formatting |
| `_create_percentile_sheet()` | 1018 | Percentile sheet with color gradients |
| `_get_column_letter()` | 1066 | Column number to Excel letter |
| `_get_percentile_color()` | 1074 | Hex color for percentile value |
| `_create_methodology_sheet()` | 1095 | Documentation sheet |
| `main()` | 1256 | CLI entry point |

**Usage:**
```bash
python analyzer.py stock_data.csv dividend_analysis.xlsx
```

---

### 3. `tickers.txt` (243 stocks)

Extensive watchlist covering all major dividend-paying sectors:

- **Utilities:** DUK, SO, NEE, WEC, EIX, ES, FE, ETR, AEP, ED, LNT, NWN, XEL, AWK, AWR, CWT, MGE, POR, NJR, NFG
- **Healthcare/Pharma:** ABT, ABBV, PFE, MRK, BMY, GSK, AMGN, JNJ, MDT, RMD, SYK, BDX, CVS, CAH
- **Energy/MLPs:** XOM, CVX, COP, VLO, ENB, ET, OKE, KMI, MPLX, EPD, OXY, GLNG, CRC
- **Financials:** JPM, GS, WFC, BRO, RLI, SEIC, CME, CINF, CB, BEN, TROW, BANF, OZK, UBSI
- **Consumer Staples:** KO, PEP, PG, CHD, GIS, KMB, CLX, HSY, KHC, MCD, SBUX, MDLZ, CPB, HRL
- **Industrials:** CAT, ITW, GWW, EMR, RPM, GD, ETN, DOV, UNP, LECO, EXPD, CHRW, NDSN, SWK, PNR
- **REITs:** PSA, AMT, KIM, IRM, O, FRT, NNN, ESS, UHT, AMH
- **Technology:** MSFT, GOOGL, AAPL, AMZN, ADI, INTU, PAYX, ADP, JKHY
- **Chemicals/Materials:** APD, LIN, ECL, PPG, SHW, RPM, FUL, SCL, EMN, DD, ALB, NUE
- **Telecom:** VZ, T, CMCSA, TMUS
- **Tobacco/Beverages:** MO, PM, STZ, BUD, DEO, BF-B

**Stocks with Known Data Issues:**
- **AMZN** - No dividend data (no dividends paid)
- **CRSP** - No dividend data (biotech)
- **WBD** - No dividend data (suspended dividends)
- **GOOGL** - Started paying dividends in 2024 (limited history)
- **TMUS** - Started paying dividends in 2023 (~2 years history)

---

### 4. `stock_data.csv`

**Current Status:** Valid and current (generated 2026-02-07)
- 39 columns (see fetcher metrics table above)
- 243 data rows (one per ticker)
- 129 KB

---

### 5. Other Files

- **`requirements.txt`** - Lists yfinance>=0.2.32 and pandas>=2.0.0 (numpy and openpyxl also required but not listed)
- **`README.md`** (341 lines) - Comprehensive documentation of the system
- **`stock_data_fmp.csv`** - Legacy data file (alternate data source)
- **`stock_data_updated.csv`** - Legacy data file

---

## Column Name Mapping

The analyzer automatically maps fetcher column names to internal format via `_normalize_columns()`. Key mappings:

```
ticker           -> Ticker
forward_dividend_yield -> Dividend_Yield
dividend_growth_1yr    -> Div_Growth_1yr
dividend_growth_5yr    -> Div_Growth_5yr
dividend_growth_std    -> Div_Growth_Std
dividend_streak_years  -> Div_Streak_Years
eps_growth_1yr         -> EPS_Growth_1yr
eps_growth_5yr         -> EPS_Growth_5yr
eps_growth_std         -> EPS_Growth_Std
payout_ratio           -> Payout_Ratio
debt_to_equity         -> Debt_to_Equity
fcf_dividend_coverage  -> FCF_Coverage
distance_to_default    -> Distance_to_Default
graham_margin_of_safety_pct -> Graham_Margin
gordon_margin_of_safety_pct -> Gordon_Margin
```

---

## Dependencies

```
yfinance >= 0.2.32
pandas >= 2.0.0
numpy        (used in both files, not in requirements.txt)
openpyxl     (used in analyzer, not in requirements.txt)
```

---

## Common User Requests

### "Run the data fetch"
```bash
python stock_data_fetcher.py tickers.txt stock_data.csv
```
Takes ~40 minutes for 243 stocks (10s delay each).

### "Analyze the stocks"
```bash
python analyzer.py stock_data.csv
```
Generates console output + dividend_analysis.xlsx.

### "Add a new stock"
1. Add ticker to tickers.txt
2. Re-run stock_data_fetcher.py

### "Why is data missing for X stock?"
Check if: recently started dividends, recent spinoff/IPO, suspended dividends, or never paid dividends.

---

## Important Gotchas

### 1. Analyzer Filename
The analyzer is `analyzer.py`, NOT `dividend_analyzer.py`.

### 2. Column Name Mapping
- Fetcher outputs lowercase_with_underscores (e.g., `forward_dividend_yield`)
- Analyzer normalizes to Title_Case (e.g., `Dividend_Yield`)
- Mapping is handled automatically in `_normalize_columns()`

### 3. Two Graham Calculations
- **Graham Intrinsic Value** (fetcher): `V = [EPS x (8.5 + 2g) x 4.4] / Y`
- **Graham Number** (analyzer): `sqrt(22.5 x EPS x Book Value)`
- Holy Grail classification uses Graham Number margin (>=25%)

### 4. Missing Data Handling
- Some stocks will have missing fields (None/null values)
- This is expected and normal - don't try to "fix" it
- Analyzer fills missing Distance_to_Default with -10 (penalty)
- Percentile ranking fills NaN with extreme values to rank at bottom

### 5. Rate Limiting
- 10-second delay between tickers is INTENTIONAL
- Do not remove or reduce this delay
- Yahoo Finance will block requests if fetching too quickly

---

## Investment Philosophy (Multi-Lens Approach)

### 1. Dividend Triangle (Growth Quality)
- Growing dividends: >4.5% ideal (1yr AND 5yr)
- Sustainable payouts: <80% payout ratio
- Business fundamentals: Positive revenue and EPS growth
- Moderate yields: 2-6% range (avoiding yield traps)

### 2. Ben Graham Value Investing
- Graham Number margin of safety >= 25%
- Price to Book awareness
- Conservative growth caps (25% max)

### 3. Gordon Growth Model
- Margin of safety >= 15%
- 10% required return hurdle
- Best for stable, mature dividend payers

### 4. Free Cash Flow
- FCF coverage >= 2.0x dividends paid
- Validates dividend sustainability beyond earnings

### 5. Credit Risk (Merton Model)
- Distance to Default > 3.0 = very safe
- Identifies solvency risk before it materializes

### The Holy Grail Stocks
Ideal Profile AND Graham Number undervalued (25%+) AND Gordon undervalued (15%+).

---

## File Modification Rules

### DO NOT modify without user approval:
- tickers.txt (user manages their watchlist)
- Column names/structure in fetcher output
- Scoring weights in analyzer
- Rate limiting delays

### Safe to modify:
- README.md / CLAUDE.md documentation
- Bug fixes with clear explanation
- Error handling improvements

---

## When Helping User

### Always Ask First:
- Changes to scoring methodology
- Changes to data structure
- Adding/removing tickers
- Modifying rate limiting

### Safe to Do Immediately:
- Read files to answer questions
- Explain how code works
- Suggest improvements (but don't implement without approval)
- Debug data issues
- Update documentation

---

## Emergency Recovery

### If stock_data.csv is corrupted:
```bash
python stock_data_fetcher.py tickers.txt stock_data.csv
```

### If tickers.txt has duplicates:
```bash
sort tickers.txt | uniq > tickers_clean.txt && mv tickers_clean.txt tickers.txt
```

### If dependencies are missing:
```bash
pip install yfinance pandas numpy openpyxl
```

---

**End of Context File**
