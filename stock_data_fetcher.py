#!/usr/bin/env python3
"""
Stock Data Fetcher - Yahoo Finance
Fetches dividend, revenue, EPS, and buyback data for a list of stock tickers.
"""

import csv
import sys
import time
from typing import Dict, Optional, List
import numpy as np
import yfinance as yf
import pandas as pd

# ============================================================================
# CONFIGURABLE PARAMETERS
# ============================================================================
# Current AAA Corporate Bond Yield (update periodically)
# Source: https://fred.stlouisfed.org/series/AAA
AAA_BOND_YIELD = 5.0  # As of January 2026


def read_tickers(input_file: str) -> List[str]:
    """Read ticker symbols from a line-delimited input file."""
    try:
        with open(input_file, 'r') as f:
            tickers = [line.strip().upper() for line in f if line.strip()]
        return tickers
    except FileNotFoundError:
        print(f"Error: Input file '{input_file}' not found.")
        sys.exit(1)


def calculate_growth(old_value: Optional[float], new_value: Optional[float]) -> Optional[float]:
    """Calculate percentage growth between two values."""
    if old_value is None or new_value is None or pd.isna(old_value) or pd.isna(new_value):
        return None
    if old_value == 0:
        return None
    return ((new_value - old_value) / abs(old_value)) * 100


def calculate_cagr(start_value: Optional[float], end_value: Optional[float], years: int) -> Optional[float]:
    """Calculate Compound Annual Growth Rate."""
    if start_value is None or end_value is None or pd.isna(start_value) or pd.isna(end_value):
        return None
    if start_value <= 0 or end_value <= 0 or years <= 0:
        return None
    return (((end_value / start_value) ** (1 / years)) - 1) * 100


def calculate_graham_intrinsic_value(eps: Optional[float],
                                     growth_rate: Optional[float],
                                     aaa_yield: float = AAA_BOND_YIELD) -> Optional[float]:
    """
    Calculate Ben Graham's intrinsic value using the growth-adjusted formula.

    Formula: V = [EPS × (8.5 + 2g) × 4.4] / Y

    Where:
    - EPS = Trailing 12-month earnings per share
    - 8.5 = P/E base for a no-growth company
    - g = Expected 7-10 year EPS growth rate (using 5yr historical as proxy)
    - 4.4 = Average yield of AAA corporate bonds in 1962
    - Y = Current yield on AAA corporate bonds

    Growth rate is capped at 25% per Graham's conservative approach.
    """
    if eps is None or growth_rate is None or pd.isna(eps) or pd.isna(growth_rate):
        return None
    if eps <= 0:
        return None
    if aaa_yield <= 0:
        return None

    # Cap growth rate at 25% per Graham's guidance
    g = min(growth_rate, 25.0)
    # Use 0 if growth is negative
    g = max(g, 0.0)

    intrinsic_value = (eps * (8.5 + 2 * g) * 4.4) / aaa_yield
    return intrinsic_value


def calculate_gordon_growth_value(annual_dividend: Optional[float],
                                  growth_rate: Optional[float],
                                  required_return: float = 10.0) -> Optional[float]:
    """
    Calculate intrinsic value using the Gordon Growth Model (Dividend Discount Model).

    Formula: V = D₁ / (r - g)
    Where:
    - D₁ = Next year's expected dividend = D₀ × (1 + g)
    - r = Required rate of return (default 10%)
    - g = Dividend growth rate (as percentage)

    Note: Model only valid when r > g (required return exceeds growth rate).
    """
    if annual_dividend is None or growth_rate is None:
        return None
    if pd.isna(annual_dividend) or pd.isna(growth_rate):
        return None
    if annual_dividend <= 0:
        return None

    # Convert growth rate from percentage to decimal
    g = growth_rate / 100
    r = required_return / 100

    # Model only works when r > g
    if r <= g:
        return None

    # Calculate next year's expected dividend
    d1 = annual_dividend * (1 + g)

    # Gordon Growth Model formula
    intrinsic_value = d1 / (r - g)
    return intrinsic_value


def calculate_equity_volatility(ticker, period: str = "1y") -> Optional[float]:
    """
    Calculate annualized equity volatility from historical daily returns.

    Returns the annualized standard deviation of daily log returns.
    This is used in the Merton Distance to Default model.
    """
    try:
        hist = ticker.history(period=period)
        if hist is None or hist.empty or len(hist) < 30:
            return None

        # Calculate daily log returns
        prices = hist['Close'].dropna()
        if len(prices) < 30:
            return None

        log_returns = np.log(prices / prices.shift(1)).dropna()

        # Annualize: daily std * sqrt(252 trading days)
        daily_std = log_returns.std()
        annualized_volatility = daily_std * np.sqrt(252) * 100  # as percentage

        return float(annualized_volatility)
    except Exception:
        return None


def calculate_distance_to_default(market_cap: Optional[float],
                                   total_debt: Optional[float],
                                   short_term_debt: Optional[float],
                                   long_term_debt: Optional[float],
                                   equity_volatility: Optional[float],
                                   risk_free_rate: float = 4.5) -> Optional[float]:
    """
    Calculate Merton's Distance to Default (DD).

    This measures how many standard deviations away a company is from defaulting.
    Higher values = safer (more distant from default).

    Formula: DD = [ln(V/D) + (r - 0.5σ²)T] / (σ√T)

    Where:
    - V = Market value of assets ≈ Market Cap + Total Debt
    - D = Default point = Short-term debt + 0.5 × Long-term debt
    - σ = Asset volatility (approximated from equity volatility)
    - r = Risk-free rate
    - T = Time horizon (1 year)

    Interpretation:
    - DD > 3.0: Very safe (investment grade)
    - DD 2.0-3.0: Safe
    - DD 1.0-2.0: Moderate risk
    - DD < 1.0: High risk (potential distress)
    """
    if market_cap is None or pd.isna(market_cap) or market_cap <= 0:
        return None
    if equity_volatility is None or pd.isna(equity_volatility) or equity_volatility <= 0:
        return None

    # Handle missing debt data
    if total_debt is None or pd.isna(total_debt):
        total_debt = 0
    if short_term_debt is None or pd.isna(short_term_debt):
        short_term_debt = 0
    if long_term_debt is None or pd.isna(long_term_debt):
        long_term_debt = 0

    # If no debt, company can't default - return high DD
    if total_debt <= 0 and short_term_debt <= 0 and long_term_debt <= 0:
        return 10.0  # Very safe, no debt

    # Calculate asset value (simplified: equity + debt)
    V = market_cap + total_debt

    # Calculate default point (Moody's KMV approach)
    # Default point = Short-term debt + 0.5 × Long-term debt
    if short_term_debt > 0 or long_term_debt > 0:
        D = short_term_debt + 0.5 * long_term_debt
    else:
        D = total_debt * 0.75  # Approximate if breakdown unavailable

    if D <= 0:
        return 10.0  # No default point means very safe

    # Convert rates to decimals
    sigma = equity_volatility / 100  # Equity volatility as proxy for asset volatility
    r = risk_free_rate / 100
    T = 1.0  # 1-year horizon

    # Merton Distance to Default formula
    try:
        dd = (np.log(V / D) + (r - 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
        return float(dd)
    except Exception:
        return None


def calculate_growth_consistency(annual_values) -> Optional[float]:
    """
    Calculate the consistency of year-over-year growth rates.

    Returns the standard deviation of annual growth rates.
    Lower values = more consistent growth (better).

    For example:
    - CALM (erratic): growth rates of -50%, +100%, -30%, +80% -> high std dev
    - KO (consistent): growth rates of 4%, 5%, 4%, 5% -> low std dev
    """
    if annual_values is None or len(annual_values) < 3:
        return None

    try:
        # Calculate year-over-year growth rates
        growth_rates = []
        for i in range(1, len(annual_values)):
            prev_val = annual_values.iloc[i-1]
            curr_val = annual_values.iloc[i]

            if prev_val and prev_val != 0 and not pd.isna(prev_val) and not pd.isna(curr_val):
                growth = ((curr_val - prev_val) / abs(prev_val)) * 100
                growth_rates.append(growth)

        if len(growth_rates) < 2:
            return None

        # Return standard deviation of growth rates
        import numpy as np
        return float(np.std(growth_rates))

    except Exception:
        return None


def calculate_dividend_streak(dividends_series) -> int:
    """
    Calculate consecutive years of dividend increases.

    Returns the number of consecutive years where the dividend was maintained or increased.
    This identifies "Dividend Aristocrats" (25+ years) and "Dividend Champions" (10+ years).
    """
    if dividends_series is None or len(dividends_series) == 0:
        return 0

    try:
        # Group by year and sum
        div_series = dividends_series[dividends_series > 0]
        annual_divs = div_series.groupby(div_series.index.year).sum()
        annual_divs = annual_divs.sort_index()

        if len(annual_divs) < 2:
            return 0

        # Count consecutive years of increases/maintenance
        streak = 0
        for i in range(len(annual_divs) - 1, 0, -1):
            current_year_div = annual_divs.iloc[i]
            prev_year_div = annual_divs.iloc[i - 1]

            # Check if dividend was maintained or increased
            if current_year_div >= prev_year_div:
                streak += 1
            else:
                break

        return streak

    except Exception as e:
        return 0


def get_stock_data(symbol: str) -> Dict[str, Optional[float]]:
    """Fetch all stock data for a given ticker symbol."""
    print(f"Fetching data for {symbol}...")

    data = {
        'ticker': symbol,
        'current_price': None,
        'forward_dividend_yield': None,
        'annual_dividend': None,
        'dividend_growth_1yr': None,
        'dividend_growth_5yr': None,
        'dividend_growth_std': None,
        'dividend_streak_years': None,
        'payout_ratio': None,
        'debt_to_equity': None,
        'operating_cash_flow': None,
        'capital_expenditures': None,
        'free_cash_flow': None,
        'fcf_per_share': None,
        'fcf_dividend_coverage': None,
        'revenue_growth_1yr': None,
        'revenue_growth_5yr': None,
        'eps_growth_1yr': None,
        'eps_growth_5yr': None,
        'eps_growth_std': None,
        'trailing_eps': None,
        'book_value_per_share': None,
        'beta': None,
        'shares_outstanding': None,
        'shares_outstanding_change_1yr': None,
        'repurchase_amount_latest': None,
        'graham_intrinsic_value': None,
        'graham_margin_of_safety_pct': None,
        'price_to_book': None,
        'price_to_graham': None,
        'gordon_intrinsic_value': None,
        'gordon_margin_of_safety_pct': None,
        'price_to_gordon': None,
        # Distance to Default fields
        'total_debt': None,
        'short_term_debt': None,
        'long_term_debt': None,
        'market_cap': None,
        'equity_volatility': None,
        'distance_to_default': None
    }

    try:
        ticker = yf.Ticker(symbol)

        # Get dividend data from historical dividends and calculate forward yield
        try:
            dividends = ticker.dividends
            if dividends is not None and len(dividends) > 0:
                # Group by year and sum
                div_series = dividends[dividends > 0]
                annual_divs = div_series.groupby(div_series.index.year).sum()
                annual_divs = annual_divs.sort_index()

                # Calculate forward dividend yield from most recent dividend annualized
                if len(div_series) > 0:
                    # Get the most recent dividend payment
                    most_recent_div = div_series.iloc[-1]

                    # Estimate frequency (quarterly = 4, monthly = 12, etc.)
                    # Look at last 12 months of dividend payments to estimate frequency
                    one_year_ago = div_series.index[-1] - pd.DateOffset(years=1)
                    recent_divs = div_series[div_series.index > one_year_ago]
                    payment_frequency = len(recent_divs) if len(recent_divs) > 0 else 4

                    # Annualize the most recent dividend
                    forward_annual_div = most_recent_div * payment_frequency

                    # Get current price from history
                    hist = ticker.history(period="5d")
                    if not hist.empty and 'Close' in hist.columns:
                        current_price = hist['Close'].iloc[-1]
                        if current_price > 0:
                            data['forward_dividend_yield'] = (forward_annual_div / current_price) * 100

                # 1-year dividend growth
                if len(annual_divs) >= 2:
                    data['dividend_growth_1yr'] = calculate_growth(
                        annual_divs.iloc[-2],
                        annual_divs.iloc[-1]
                    )

                # 5-year dividend growth
                if len(annual_divs) >= 6:
                    data['dividend_growth_5yr'] = calculate_cagr(
                        annual_divs.iloc[-6],
                        annual_divs.iloc[-1],
                        5
                    )

                # Dividend growth consistency (std dev of annual growth rates)
                # Use last 6 years of data if available
                if len(annual_divs) >= 3:
                    data['dividend_growth_std'] = calculate_growth_consistency(annual_divs.tail(6))

                # Calculate dividend streak (consecutive years of increases)
                data['dividend_streak_years'] = calculate_dividend_streak(dividends)
        except Exception as e:
            pass

        # Get payout ratio from cashflow and income statement
        try:
            cashflow = ticker.cashflow
            income_stmt = ticker.income_stmt

            if cashflow is not None and not cashflow.empty and income_stmt is not None and not income_stmt.empty:
                # Find cash dividends paid
                dividend_row = None
                for idx in cashflow.index:
                    if 'Cash Dividends Paid' in str(idx) or 'Dividends Paid' in str(idx):
                        dividend_row = idx
                        break

                # Find net income
                net_income_row = None
                for idx in income_stmt.index:
                    if 'Net Income' in str(idx):
                        net_income_row = idx
                        break

                if dividend_row and net_income_row:
                    dividends_paid = cashflow.loc[dividend_row].dropna().sort_index()
                    net_income = income_stmt.loc[net_income_row].dropna().sort_index()

                    # Use most recent year where both are available
                    if len(dividends_paid) > 0 and len(net_income) > 0:
                        # Get the most recent dividend payment (typically negative)
                        recent_div = abs(dividends_paid.iloc[-1])
                        recent_income = net_income.iloc[-1]

                        if recent_income > 0:
                            data['payout_ratio'] = (recent_div / recent_income) * 100
        except Exception as e:
            pass

        # Get Free Cash Flow data from cashflow statement
        try:
            cashflow = ticker.cashflow
            if cashflow is not None and not cashflow.empty:
                # Find Operating Cash Flow
                ocf_row = None
                for idx in cashflow.index:
                    if 'Operating Cash Flow' in str(idx) or 'Total Cash From Operating Activities' in str(idx):
                        ocf_row = idx
                        break

                # Find Capital Expenditures
                capex_row = None
                for idx in cashflow.index:
                    if 'Capital Expenditure' in str(idx) or 'Capital Expenditures' in str(idx):
                        capex_row = idx
                        break

                if ocf_row:
                    ocf_values = cashflow.loc[ocf_row].dropna().sort_index()
                    if len(ocf_values) > 0:
                        data['operating_cash_flow'] = ocf_values.iloc[-1]

                if capex_row:
                    capex_values = cashflow.loc[capex_row].dropna().sort_index()
                    if len(capex_values) > 0:
                        # CapEx is typically negative, store as positive for easier reading
                        data['capital_expenditures'] = abs(capex_values.iloc[-1])

                # Calculate Free Cash Flow
                if data['operating_cash_flow'] and data['capital_expenditures']:
                    data['free_cash_flow'] = data['operating_cash_flow'] - data['capital_expenditures']

                # Calculate FCF per share
                if data['free_cash_flow'] and data.get('shares_outstanding'):
                    data['fcf_per_share'] = data['free_cash_flow'] / data['shares_outstanding']

                # Calculate FCF Dividend Coverage (how many times FCF covers dividends)
                if data['free_cash_flow']:
                    # Find dividends paid from cashflow
                    dividend_row = None
                    for idx in cashflow.index:
                        if 'Cash Dividends Paid' in str(idx) or 'Dividends Paid' in str(idx):
                            dividend_row = idx
                            break

                    if dividend_row:
                        dividends_paid = cashflow.loc[dividend_row].dropna().sort_index()
                        if len(dividends_paid) > 0:
                            recent_div_paid = abs(dividends_paid.iloc[-1])
                            if recent_div_paid > 0:
                                data['fcf_dividend_coverage'] = data['free_cash_flow'] / recent_div_paid
        except Exception as e:
            pass

        # Get revenue data from income statement
        try:
            income_stmt = ticker.income_stmt
            if income_stmt is not None and not income_stmt.empty:
                # Find revenue row
                revenue_row = None
                for idx in income_stmt.index:
                    if 'Total Revenue' in str(idx):
                        revenue_row = idx
                        break

                if revenue_row:
                    revenues = income_stmt.loc[revenue_row].dropna().sort_index()

                    # 1-year revenue growth
                    if len(revenues) >= 2:
                        data['revenue_growth_1yr'] = calculate_growth(
                            revenues.iloc[-2],
                            revenues.iloc[-1]
                        )

                    # 5-year revenue growth
                    if len(revenues) >= 6:
                        data['revenue_growth_5yr'] = calculate_cagr(
                            revenues.iloc[-6],
                            revenues.iloc[-1],
                            5
                        )
                    elif len(revenues) >= 4:
                        years = len(revenues) - 1
                        data['revenue_growth_5yr'] = calculate_cagr(
                            revenues.iloc[0],
                            revenues.iloc[-1],
                            years
                        )
        except Exception as e:
            pass

        # Get EPS data from income statement
        try:
            income_stmt = ticker.income_stmt
            if income_stmt is not None and not income_stmt.empty:
                # Find diluted EPS row
                eps_row = None
                for idx in income_stmt.index:
                    if 'Diluted EPS' in str(idx):
                        eps_row = idx
                        break

                if eps_row:
                    eps_values = income_stmt.loc[eps_row].dropna().sort_index()

                    # 1-year EPS growth
                    if len(eps_values) >= 2:
                        data['eps_growth_1yr'] = calculate_growth(
                            eps_values.iloc[-2],
                            eps_values.iloc[-1]
                        )

                    # 5-year EPS growth
                    if len(eps_values) >= 6:
                        data['eps_growth_5yr'] = calculate_cagr(
                            eps_values.iloc[-6],
                            eps_values.iloc[-1],
                            5
                        )
                    elif len(eps_values) >= 4:
                        years = len(eps_values) - 1
                        data['eps_growth_5yr'] = calculate_cagr(
                            eps_values.iloc[0],
                            eps_values.iloc[-1],
                            years
                        )

                    # EPS growth consistency (std dev of annual growth rates)
                    if len(eps_values) >= 3:
                        data['eps_growth_std'] = calculate_growth_consistency(eps_values.tail(6))
        except Exception as e:
            pass

        # Get shares outstanding change from balance sheet
        try:
            balance_sheet = ticker.balance_sheet
            if balance_sheet is not None and not balance_sheet.empty:
                # Find shares row
                shares_row = None
                for idx in balance_sheet.index:
                    if 'Ordinary Shares Number' in str(idx):
                        shares_row = idx
                        break

                if shares_row:
                    shares = balance_sheet.loc[shares_row].dropna().sort_index()
                    if len(shares) >= 1:
                        # Get current shares outstanding
                        data['shares_outstanding'] = shares.iloc[-1]
                    if len(shares) >= 2:
                        data['shares_outstanding_change_1yr'] = calculate_growth(
                            shares.iloc[-2],
                            shares.iloc[-1]
                        )

                # Get debt data for Distance to Default calculation
                # Total Debt
                for idx in balance_sheet.index:
                    if 'Total Debt' in str(idx):
                        debt_series = balance_sheet.loc[idx].dropna().sort_index()
                        if len(debt_series) > 0:
                            data['total_debt'] = debt_series.iloc[-1]
                        break

                # Current/Short-term Debt
                for idx in balance_sheet.index:
                    if 'Current Debt' in str(idx) or 'Short Term Debt' in str(idx):
                        debt_series = balance_sheet.loc[idx].dropna().sort_index()
                        if len(debt_series) > 0:
                            data['short_term_debt'] = debt_series.iloc[-1]
                        break

                # Long-term Debt
                for idx in balance_sheet.index:
                    if 'Long Term Debt' in str(idx) and 'Current' not in str(idx):
                        debt_series = balance_sheet.loc[idx].dropna().sort_index()
                        if len(debt_series) > 0:
                            data['long_term_debt'] = debt_series.iloc[-1]
                        break
        except Exception as e:
            pass

        # Get buyback data from cashflow
        try:
            cashflow = ticker.cashflow
            if cashflow is not None and not cashflow.empty:
                # Find repurchase row
                repurchase_row = None
                for idx in cashflow.index:
                    if 'Repurchase Of Capital Stock' in str(idx):
                        repurchase_row = idx
                        break

                if repurchase_row:
                    repurchases = cashflow.loc[repurchase_row].dropna().sort_index()
                    if len(repurchases) > 0:
                        data['repurchase_amount_latest'] = abs(repurchases.iloc[-1])
        except Exception as e:
            pass

        # Get current price, EPS, book value, and calculate valuation metrics
        try:
            # Get current price
            hist = ticker.history(period="5d")
            if not hist.empty and 'Close' in hist.columns:
                data['current_price'] = hist['Close'].iloc[-1]

            # Get info data
            info = ticker.info
            if info:
                # Get trailing EPS
                if 'trailingEps' in info:
                    data['trailing_eps'] = info.get('trailingEps')

                # Get book value per share
                if 'bookValue' in info:
                    data['book_value_per_share'] = info.get('bookValue')

                # Get beta
                if 'beta' in info:
                    data['beta'] = info.get('beta')

                # Get debt to equity ratio
                if 'debtToEquity' in info:
                    data['debt_to_equity'] = info.get('debtToEquity')

            # Calculate annual dividend from forward yield
            if data['forward_dividend_yield'] and data['current_price']:
                data['annual_dividend'] = (data['forward_dividend_yield'] / 100) * data['current_price']

            # Calculate Ben Graham intrinsic value (growth-adjusted formula)
            if data['trailing_eps'] and data['eps_growth_5yr'] is not None:
                data['graham_intrinsic_value'] = calculate_graham_intrinsic_value(
                    data['trailing_eps'],
                    data['eps_growth_5yr']
                )

                # Calculate Graham margin of safety
                if data['graham_intrinsic_value'] and data['current_price']:
                    margin = ((data['graham_intrinsic_value'] - data['current_price']) /
                             data['graham_intrinsic_value']) * 100
                    data['graham_margin_of_safety_pct'] = margin
                    data['price_to_graham'] = data['current_price'] / data['graham_intrinsic_value']

            # Calculate Gordon Growth Model intrinsic value
            if data['annual_dividend'] and data['dividend_growth_5yr']:
                data['gordon_intrinsic_value'] = calculate_gordon_growth_value(
                    data['annual_dividend'],
                    data['dividend_growth_5yr'],
                    required_return=10.0
                )

                # Calculate Gordon margin of safety
                if data['gordon_intrinsic_value'] and data['current_price']:
                    margin = ((data['gordon_intrinsic_value'] - data['current_price']) /
                             data['gordon_intrinsic_value']) * 100
                    data['gordon_margin_of_safety_pct'] = margin
                    data['price_to_gordon'] = data['current_price'] / data['gordon_intrinsic_value']

            # Calculate Price to Book ratio
            if data['book_value_per_share'] and data['current_price']:
                data['price_to_book'] = data['current_price'] / data['book_value_per_share']

            # Calculate Market Cap for Distance to Default
            if data['current_price'] and data['shares_outstanding']:
                data['market_cap'] = data['current_price'] * data['shares_outstanding']

            # Calculate Equity Volatility (1-year annualized)
            data['equity_volatility'] = calculate_equity_volatility(ticker, period="1y")

            # Calculate Distance to Default (Merton model)
            if data['market_cap'] and data['equity_volatility']:
                data['distance_to_default'] = calculate_distance_to_default(
                    market_cap=data['market_cap'],
                    total_debt=data['total_debt'],
                    short_term_debt=data['short_term_debt'],
                    long_term_debt=data['long_term_debt'],
                    equity_volatility=data['equity_volatility']
                )

        except Exception as e:
            pass

    except Exception as e:
        print(f"  Error: {e}")

    return data


def write_to_csv(data: List[Dict], output_file: str):
    """Write stock data to CSV file."""
    if not data:
        print("No data to write.")
        return

    fieldnames = [
        'ticker',
        'current_price',
        'forward_dividend_yield',
        'annual_dividend',
        'dividend_growth_1yr',
        'dividend_growth_5yr',
        'dividend_growth_std',
        'dividend_streak_years',
        'payout_ratio',
        'debt_to_equity',
        'operating_cash_flow',
        'capital_expenditures',
        'free_cash_flow',
        'fcf_per_share',
        'fcf_dividend_coverage',
        'revenue_growth_1yr',
        'revenue_growth_5yr',
        'eps_growth_1yr',
        'eps_growth_5yr',
        'eps_growth_std',
        'trailing_eps',
        'book_value_per_share',
        'beta',
        'shares_outstanding',
        'shares_outstanding_change_1yr',
        'repurchase_amount_latest',
        'graham_intrinsic_value',
        'graham_margin_of_safety_pct',
        'price_to_book',
        'price_to_graham',
        'gordon_intrinsic_value',
        'gordon_margin_of_safety_pct',
        'price_to_gordon',
        # Distance to Default fields
        'total_debt',
        'short_term_debt',
        'long_term_debt',
        'market_cap',
        'equity_volatility',
        'distance_to_default'
    ]

    with open(output_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

    print(f"\nData written to {output_file}")


def main():
    """Main function to orchestrate the data fetching."""
    if len(sys.argv) < 2:
        print("Usage: python stock_data_fetcher.py <input_file> [output_file]")
        print("  input_file: Text file with one ticker symbol per line")
        print("  output_file: CSV output file (default: stock_data.csv)")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else 'stock_data.csv'

    # Read tickers
    tickers = read_tickers(input_file)
    print(f"Found {len(tickers)} ticker(s) to process.\n")

    # Fetch data for each ticker
    all_data = []
    for i, ticker in enumerate(tickers):
        data = get_stock_data(ticker)
        all_data.append(data)

        # Sleep between requests to avoid rate limiting
        if i < len(tickers) - 1:  # Don't sleep after the last ticker
            print(f"Waiting 10 seconds before next ticker...")
            time.sleep(10)

    # Write to CSV
    write_to_csv(all_data, output_file)

    print(f"\nDone! Successfully fetched data for {len(tickers)} tickers.")


if __name__ == '__main__':
    main()
