# Dividend Growth Stock Analysis Tool

A Python-based dividend investing research tool that fetches financial data and analyzes stocks using the "Dividend Triangle" methodology to identify quality dividend growth opportunities.

## Overview

This project consists of two main components:

1. **Stock Data Fetcher** - Collects financial metrics from Yahoo Finance
2. **Dividend Analyzer** - Scores and ranks stocks based on dividend growth criteria

## Quick Start

### Prerequisites

```bash
# Create and activate virtual environment
python3 -m venv dividends
source dividends/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Basic Usage

```bash
# Step 1: Fetch stock data
python stock_data_fetcher.py tickers.txt stock_data.csv

# Step 2: Analyze the data
python dividend_analyzer.py stock_data.csv
```

## Components

### 1. Stock Data Fetcher (`stock_data_fetcher.py`)

Fetches comprehensive financial data from Yahoo Finance for dividend analysis.

**Usage:**
```bash
python stock_data_fetcher.py <input_file> [output_file]
```

**Arguments:**
- `input_file`: Text file with one ticker symbol per line (e.g., `tickers.txt`)
- `output_file`: Optional CSV output filename (default: `stock_data.csv`)

**Data Collected (25 metrics):**

| Metric | Description |
|--------|-------------|
| **Price & Dividend Data** |
| `current_price` | Current stock price ($) |
| `forward_dividend_yield` | Annualized forward dividend yield (%) based on most recent payment |
| `annual_dividend` | Annual dividend amount ($) |
| `dividend_growth_1yr` | Year-over-year dividend growth (%) |
| `dividend_growth_5yr` | 5-year dividend CAGR (%) |
| `dividend_streak_years` | Consecutive years of dividend increases |
| **Financial Performance** |
| `payout_ratio` | Dividends paid / Net income (%) |
| `debt_to_equity` | Total debt / Total equity ratio |
| `revenue_growth_1yr` | Year-over-year revenue growth (%) |
| `revenue_growth_5yr` | 5-year revenue CAGR (%) |
| `eps_growth_1yr` | Year-over-year EPS growth (%) |
| `eps_growth_5yr` | 5-year EPS CAGR (%) |
| `trailing_eps` | Trailing 12-month earnings per share ($) |
| `book_value_per_share` | Book value per share ($) |
| `beta` | Stock volatility relative to market |
| **Capital Allocation** |
| `shares_outstanding_change_1yr` | Change in share count (%), negative = buybacks |
| `repurchase_amount_latest` | Most recent stock buyback amount ($) |
| **Ben Graham Valuation** |
| `graham_intrinsic_value` | Fair value using Graham's formula ($) |
| `graham_margin_of_safety_pct` | Discount to Graham value (%) |
| `price_to_graham` | Current price / Graham value ratio |
| **Gordon Growth Model Valuation** |
| `gordon_intrinsic_value` | Fair value using Gordon Growth Model ($) |
| `gordon_margin_of_safety_pct` | Discount to Gordon value (%) |
| `price_to_gordon` | Current price / Gordon value ratio |
| **Other Ratios** |
| `price_to_book` | Price to book value ratio |

**Valuation Models Implemented:**

1. **Ben Graham Intrinsic Value**
   - Formula: `V = [EPS × (8.5 + 2g) × 4.4] / Y`
   - Uses trailing EPS and 5-year EPS growth rate
   - Conservative approach with 25% growth cap
   - Adjusts for current bond yields (default 4.5%)

2. **Gordon Growth Model (Dividend Discount Model)**
   - Formula: `V = D₁ / (r - g)`
   - Uses current dividend and 5-year dividend growth
   - Assumes 10% required rate of return
   - Only valid when required return exceeds growth rate

**Features:**
- Automatic rate limiting (10-second delay between tickers)
- Graceful error handling for missing data
- Forward dividend yield calculation based on detected payment frequency
- CAGR calculations for multi-year growth rates
- Triple valuation framework: Growth + Graham + Gordon

**Example:**
```bash
python stock_data_fetcher.py tickers.txt my_analysis.csv
```

### 2. Dividend Analyzer (`dividend_analyzer.py`)

Analyzes and ranks stocks using the "Dividend Triangle" methodology.

**Usage:**
```bash
python dividend_analyzer.py <csv_file>
```

**Analysis Framework:**

The Dividend Triangle methodology evaluates stocks across multiple dimensions:

**Weighted Scoring (0-100 scale):**
- **Dividend Growth** (25%) - Primary focus, average of 1-year and 5-year growth
- **Earnings Growth** (20%) - Sustainability of dividend payments
- **Revenue Growth** (15%) - Foundation for future growth
- **Dividend Yield** (15%) - Current income generation
- **Payout Safety** (15%) - Lower ratios provide more room for growth
- **Sustainability** (10%) - Overall consistency across metrics

**Stock Classifications:**

1. **Ideal Profile Stocks** (marked with ★)
   - Dividend Growth: 7%+ (1-year OR 5-year)
   - Dividend Yield: 2-5%
   - Represents the "sweet spot" of growth and income

2. **High Growth Stocks**
   - Dividend Growth: 10%+ (5-year)

3. **Dividend Aristocrats** 👑
   - Dividend Streak: 25+ consecutive years of increases
   - Elite dividend consistency and reliability

4. **Dividend Champions** 🏅
   - Dividend Streak: 10+ consecutive years of increases
   - Strong dividend growth track record

**Output Formats:**

*Console Output:*
- Portfolio overview with summary statistics (including Aristocrats/Champions counts)
- 💎 Holy Grail stocks table (growth + Graham + Gordon)
- 🏆 Top 10 ranked stocks by composite score
- 🎯 Ben Graham value opportunities
- 📊 Gordon Growth Model opportunities
- ⭐ Ideal Profile candidates table
- 👑 Dividend Aristocrats (25+ year streaks)
- 🚀 High Growth stocks list
- 💡 Key insights (best overall, highest yield, highest growth, safest payout, best valuations)

*Excel Workbook (`dividend_analysis.xlsx`):*
- **Full Ranking** - All stocks with complete metrics including debt-to-equity and dividend streaks
- **Holy Grail** - Stocks meeting all three criteria (gold highlighting)
- **Graham Analysis** - Ben Graham undervalued stocks
- **Gordon Analysis** - Gordon Growth Model opportunities
- **Dividend Aristocrats** - 25+ year dividend increase streaks (orange highlighting)
- **Ideal Profile** - Dividend growth focus (7%+, 2-5% yield)
- **High Growth** - Stocks with 10%+ dividend growth
- **Methodology** - Complete explanation of all methodologies

## Input File Format

Create `tickers.txt` with one ticker symbol per line:

```
MSFT
AAPL
JNJ
PG
KO
```

The file currently contains 75 dividend-paying stocks across various sectors.

## Project Structure

```
dividends/
├── stock_data_fetcher.py    # Data collection script
├── dividend_analyzer.py      # Analysis and scoring script
├── tickers.txt               # List of stock symbols to analyze
├── stock_data.csv           # Generated data file (output of fetcher)
├── dividend_analysis.xlsx   # Generated analysis report (output of analyzer)
├── requirements.txt         # Python dependencies
├── README.md               # This file
└── claude.md              # Claude AI context file
```

## Workflow

```
tickers.txt (75 stock symbols)
    ↓
    ↓ (input to fetcher)
stock_data_fetcher.py
    ↓ (queries Yahoo Finance API)
    ↓
stock_data.csv (raw financial metrics)
    ↓ (input to analyzer)
dividend_analyzer.py
    ↓ (scores & ranks stocks)
    ↓
[Console Output] + dividend_analysis.xlsx
```

## Dependencies

- `yfinance >= 0.2.32` - Yahoo Finance data access
- `pandas >= 2.0.0` - Data manipulation
- `numpy` - Numerical operations
- `openpyxl` - Excel file generation

Install all dependencies:
```bash
pip install -r requirements.txt
```

## Investment Philosophy

This tool combines **three complementary investment approaches**:

### 1. Dividend Triangle (Growth Quality)
Evaluates the quality and sustainability of dividend growth:
- **Growing dividends year-over-year** - Companies that consistently raise dividends
- **Dividend streak tracking** - Identifies Aristocrats (25+ years) and Champions (10+ years)
- **Sustainable payout ratios** - Room to grow dividends without financial stress
- **Debt-to-equity analysis** - Lower leverage = safer dividends (weighted 30% in payout safety)
- **Supporting earnings and revenue growth** - Business fundamentals that enable dividend growth
- **Moderate yield levels** - Avoiding yield traps while generating income

### 2. Ben Graham Value Investing (Earnings-Based)
Uses conservative valuation to identify undervalued stocks:
- **Margin of Safety** - Buy at significant discount to intrinsic value (25%+ ideal)
- **Price to Book** - Prefer stocks trading below 1.5x book value
- **Growth-Adjusted Valuation** - Accounts for expected earnings growth
- **Conservative Assumptions** - Caps growth at 25%, adjusts for interest rates

### 3. Gordon Growth Model (Dividend-Based)
Values stocks based on their dividend stream:
- **Perpetual Dividend Growth** - Assumes constant dividend growth rate
- **Required Return** - Uses 10% hurdle rate for equity investments
- **Margin of Safety** - Identifies stocks trading below dividend-justified value
- **Income Focus** - Emphasizes current dividends and their growth

### Investment Sweet Spots

**The Holy Grail Stocks** combine all three:
1. **Dividend Growth** - 7%+ annual dividend increases (Dividend Triangle)
2. **Graham Undervalued** - 15%+ margin of safety to Graham value
3. **Gordon Undervalued** - Trading below Gordon Growth Model value
4. **Quality Fundamentals** - Strong revenue/earnings growth, sustainable payout ratios

This triple-lens approach provides:
- **Downside Protection** - Multiple valuation models reduce risk
- **Income Generation** - Focus on current dividends
- **Growth Potential** - Emphasis on increasing dividends
- **Value Discipline** - Only buy at attractive prices

This methodology is designed for long-term dividend growth investors seeking to build a portfolio that provides increasing income over time while avoiding overpaying for stocks.

## Notes & Limitations

- **Rate Limiting**: The fetcher includes a 10-second delay between tickers to avoid overwhelming Yahoo Finance servers. Expect ~12-15 minutes for 75 stocks.
- **Data Availability**: Some stocks may have missing data fields, especially newer dividend payers or companies with limited history.
- **CAGR Calculations**: Only work with positive values. Stocks with negative historical EPS/revenue will show null values.
- **Forward Dividend Yield**: Calculated by annualizing the most recent dividend payment based on detected payment frequency (quarterly, monthly, etc.).
- **Data Freshness**: Yahoo Finance data is typically 1-2 days delayed. For real-time analysis, consult your broker or financial data provider.

### Valuation Model Limitations

**Ben Graham Formula:**
- Designed for stable, mature companies with consistent earnings
- Less accurate for high-growth or cyclical businesses
- Growth rate capped at 25% per Graham's conservative approach
- Bond yield assumption (4.5%) may need adjustment based on market conditions

**Gordon Growth Model:**
- Assumes constant perpetual dividend growth (unrealistic long-term)
- Only valid when required return exceeds growth rate (r > g)
- Very sensitive to growth rate assumptions (small changes = large value swings)
- Not suitable for non-dividend paying stocks or erratic dividend payers
- Works best for stable, mature dividend aristocrats

**General:**
- All models use historical growth rates to project future performance
- Past performance does not guarantee future results
- Models provide estimates, not precise predictions
- Always use multiple valuation methods and qualitative analysis
- Consider company-specific factors: competitive moat, management quality, industry trends

## Target Audience

Individual dividend investors seeking to:
- Build or optimize a dividend growth portfolio
- Screen stocks based on multiple criteria
- Identify sustainable dividend payers
- Balance growth and income objectives

## License

This is a personal research tool. Use at your own discretion. Stock data is provided by Yahoo Finance and subject to their terms of service.

## Troubleshooting

**Issue: "Module not found" errors**
- Solution: Activate virtual environment and install dependencies
  ```bash
  source dividends/bin/activate
  pip install -r requirements.txt
  ```

**Issue: "File not found" errors**
- Solution: Ensure you're running commands from the project directory

**Issue: Fetcher is slow**
- Solution: This is intentional rate limiting. The 10-second delay prevents Yahoo Finance from blocking requests.

**Issue: Missing data for certain stocks**
- Solution: This is expected. Some stocks lack historical data, especially if they recently started paying dividends (e.g., GOOGL, TMUS) or are recent spinoffs (e.g., KVUE).

## Future Enhancements

Potential improvements:
- Add sector classification and sector-relative scoring
- Include dividend consistency/streak tracking
- Add historical score tracking over time
- Implement alerts for significant metric changes
- Add visualization charts (yield curve, growth trends)
