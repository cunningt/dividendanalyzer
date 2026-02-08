#!/usr/bin/env python3
"""
Dividend Growth & Value Stock Analyzer
Combines three investment methodologies:
1. Dividend Triangle - Growth quality scoring
2. Ben Graham - Earnings-based value investing
3. Gordon Growth Model - Dividend-based valuation
"""

import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.utils.dataframe import dataframe_to_rows
from datetime import datetime
import sys

class DividendAnalyzer:
    def __init__(self, csv_file):
        """Initialize the analyzer with stock data from CSV"""
        try:
            self.df = pd.read_csv(csv_file)
            self._normalize_columns()
            self.validate_data()
            print("✓ Data loaded successfully!")
            print(f"  Analyzing {len(self.df)} stocks\n")
        except FileNotFoundError:
            print(f"❌ Error: Could not find file '{csv_file}'")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Error loading data: {e}")
            sys.exit(1)

    def _normalize_columns(self):
        """Rename columns from fetcher format to analyzer format"""
        column_mapping = {
            'ticker': 'Ticker',
            'current_price': 'Current_Price',
            'forward_dividend_yield': 'Dividend_Yield',
            'annual_dividend': 'Annual_Dividend',
            'dividend_growth_1yr': 'Div_Growth_1yr',
            'dividend_growth_5yr': 'Div_Growth_5yr',
            'dividend_growth_std': 'Div_Growth_Std',
            'dividend_streak_years': 'Div_Streak_Years',
            'payout_ratio': 'Payout_Ratio',
            'debt_to_equity': 'Debt_to_Equity',
            'operating_cash_flow': 'Operating_Cash_Flow',
            'capital_expenditures': 'CapEx',
            'free_cash_flow': 'Free_Cash_Flow',
            'fcf_per_share': 'FCF_Per_Share',
            'fcf_dividend_coverage': 'FCF_Coverage',
            'revenue_growth_1yr': 'Revenue_Growth_1yr',
            'revenue_growth_5yr': 'Revenue_Growth_5yr',
            'eps_growth_1yr': 'EPS_Growth_1yr',
            'eps_growth_5yr': 'EPS_Growth_5yr',
            'eps_growth_std': 'EPS_Growth_Std',
            'trailing_eps': 'Trailing_EPS',
            'book_value_per_share': 'Book_Value',
            'beta': 'Beta',
            'shares_outstanding': 'Shares_Outstanding',
            'shares_outstanding_change_1yr': 'Shares_Change',
            'repurchase_amount_latest': 'Buyback_Amount',
            'graham_intrinsic_value': 'Graham_Value',
            'graham_margin_of_safety_pct': 'Graham_Margin',
            'price_to_book': 'Price_to_Book',
            'price_to_graham': 'Price_to_Graham',
            'gordon_intrinsic_value': 'Gordon_Value',
            'gordon_margin_of_safety_pct': 'Gordon_Margin',
            'price_to_gordon': 'Price_to_Gordon',
            # Distance to Default mappings
            'total_debt': 'Total_Debt',
            'short_term_debt': 'Short_Term_Debt',
            'long_term_debt': 'Long_Term_Debt',
            'market_cap': 'Market_Cap',
            'equity_volatility': 'Equity_Volatility',
            'distance_to_default': 'Distance_to_Default'
        }

        self.df.rename(columns=column_mapping, inplace=True)

        # Add Company column if missing (use Ticker as placeholder)
        if 'Company' not in self.df.columns:
            self.df['Company'] = self.df['Ticker']

    def validate_data(self):
        """Check that required columns exist"""
        required_cols = ['Ticker', 'Dividend_Yield', 'Div_Growth_1yr',
                        'Div_Growth_5yr', 'EPS_Growth_1yr', 'EPS_Growth_5yr',
                        'Revenue_Growth_1yr', 'Revenue_Growth_5yr', 'Payout_Ratio']

        missing = [col for col in required_cols if col not in self.df.columns]
        if missing:
            print(f"❌ Missing required columns: {', '.join(missing)}")
            print(f"   Available columns: {', '.join(self.df.columns)}")
            sys.exit(1)

    def calculate_scores(self):
        """Calculate composite scores for each stock"""
        print("📊 Calculating dividend triangle scores...\n")

        # Normalize all metrics to 0-100 scale
        def normalize(series):
            """Normalize to 0-100, handling negatives and NaN"""
            clean_series = series.dropna()
            if len(clean_series) == 0 or clean_series.max() == clean_series.min():
                return pd.Series([50] * len(series), index=series.index)
            result = ((series - clean_series.min()) / (clean_series.max() - clean_series.min())) * 100
            return result.fillna(50)

        # Score components (weights sum to 100%)
        weights = {
            'div_growth': 0.25,      # 25% - Primary focus
            'earnings_growth': 0.20,  # 20% - Sustainability
            'revenue_growth': 0.15,   # 15% - Foundation
            'yield': 0.15,            # 15% - Current income
            'payout_safety': 0.15,    # 15% - Safety margin
            'sustainability': 0.10    # 10% - Overall health
        }

        # Calculate normalized scores
        df_scores = pd.DataFrame()
        df_scores['Ticker'] = self.df['Ticker']
        df_scores['Company'] = self.df['Company']

        # Dividend Growth Score with Consistency Adjustment
        # Penalizes stocks with erratic year-to-year growth (like CALM)
        # by reducing weight of 1yr growth when it differs significantly from 5yr
        def calculate_div_growth_with_consistency(row):
            div_1yr = row['Div_Growth_1yr'] if pd.notna(row['Div_Growth_1yr']) else 0
            div_5yr = row['Div_Growth_5yr'] if pd.notna(row['Div_Growth_5yr']) else 0

            # If either is 0 or missing, use simple average
            if div_5yr == 0 and div_1yr == 0:
                return 0
            if div_5yr == 0:
                return div_1yr * 0.3  # Heavily discount if no 5yr history
            if div_1yr == 0:
                return div_5yr  # Use 5yr if 1yr missing

            # Calculate absolute percentage point difference
            diff = abs(div_1yr - div_5yr)

            # Determine weighting based on consistency
            # Consistent (<5 pct points diff): 50/50 weighting
            # Moderate (5-15 pct points): 40/60 to 30/70
            # High inconsistency (>15 pct points): 20/80
            # Very high inconsistency (>25 pct points): 10/90

            if diff < 5:
                # Very consistent - balanced weighting
                weight_1yr = 0.5
            elif diff < 10:
                # Somewhat inconsistent
                weight_1yr = 0.4
            elif diff < 15:
                # Moderately inconsistent
                weight_1yr = 0.3
            elif diff < 25:
                # Highly inconsistent
                weight_1yr = 0.2
            else:
                # Extremely inconsistent - strongly favor 5yr average
                weight_1yr = 0.1

            weight_5yr = 1 - weight_1yr
            return div_1yr * weight_1yr + div_5yr * weight_5yr

        div_growth_avg = self.df.apply(calculate_div_growth_with_consistency, axis=1)
        df_scores['div_growth_score'] = normalize(div_growth_avg)

        # Earnings Growth Score
        eps_growth_avg = (self.df['EPS_Growth_1yr'].fillna(0) + self.df['EPS_Growth_5yr'].fillna(0)) / 2
        df_scores['earnings_score'] = normalize(eps_growth_avg)

        # Revenue Growth Score
        rev_growth_avg = (self.df['Revenue_Growth_1yr'].fillna(0) + self.df['Revenue_Growth_5yr'].fillna(0)) / 2
        df_scores['revenue_score'] = normalize(rev_growth_avg)

        # Yield Score
        df_scores['yield_score'] = normalize(self.df['Dividend_Yield'].fillna(0))

        # Payout Safety Score (lower is better for payout/debt, higher is better for FCF coverage)
        # Combines payout ratio (50%), debt-to-equity (25%), and FCF coverage (25%)
        payout_component = 100 - normalize(self.df['Payout_Ratio'].fillna(100))

        # Debt component (lower debt is better)
        debt_component = 0
        if 'Debt_to_Equity' in self.df.columns:
            debt_component = 100 - normalize(self.df['Debt_to_Equity'].fillna(100))

        # FCF Coverage component (higher coverage is better)
        # Coverage of 2x or higher is excellent, so normalize it
        fcf_component = 0
        if 'FCF_Coverage' in self.df.columns:
            fcf_component = normalize(self.df['FCF_Coverage'].fillna(0))

        # Combine components based on what's available
        if 'Debt_to_Equity' in self.df.columns and 'FCF_Coverage' in self.df.columns:
            df_scores['payout_score'] = payout_component * 0.5 + debt_component * 0.25 + fcf_component * 0.25
        elif 'Debt_to_Equity' in self.df.columns:
            df_scores['payout_score'] = payout_component * 0.7 + debt_component * 0.3
        elif 'FCF_Coverage' in self.df.columns:
            df_scores['payout_score'] = payout_component * 0.7 + fcf_component * 0.3
        else:
            df_scores['payout_score'] = payout_component

        # Sustainability Score (consistency across metrics)
        sustainability = (
            df_scores['div_growth_score'] * 0.4 +
            df_scores['earnings_score'] * 0.3 +
            df_scores['revenue_score'] * 0.3
        )
        df_scores['sustainability_score'] = sustainability

        # Calculate weighted composite score
        df_scores['Total_Score'] = (
            df_scores['div_growth_score'] * weights['div_growth'] +
            df_scores['earnings_score'] * weights['earnings_growth'] +
            df_scores['revenue_score'] * weights['revenue_growth'] +
            df_scores['yield_score'] * weights['yield'] +
            df_scores['payout_score'] * weights['payout_safety'] +
            df_scores['sustainability_score'] * weights['sustainability']
        )

        # Merge with original data
        self.results = self.df.merge(df_scores, on=['Ticker', 'Company'])
        self.results = self.results.sort_values('Total_Score', ascending=False).reset_index(drop=True)

        # Calculate market cap and buyback yield
        if 'Current_Price' in self.results.columns and 'Shares_Outstanding' in self.results.columns:
            self.results['Market_Cap'] = self.results['Current_Price'] * self.results['Shares_Outstanding']

            # Calculate buyback yield (buybacks / market cap) as a percentage
            if 'Buyback_Amount' in self.results.columns:
                # Note: Buyback amounts are typically negative in cashflow, so we use absolute value
                self.results['Buyback_Yield'] = (
                    self.results['Buyback_Amount'].abs() / self.results['Market_Cap'] * 100
                ).replace([np.inf, -np.inf], np.nan)
            else:
                self.results['Buyback_Yield'] = np.nan
        else:
            self.results['Market_Cap'] = np.nan
            self.results['Buyback_Yield'] = np.nan

        # Identify "Ideal Profile" stocks - Comprehensive quality criteria
        # - Yield: 2-6%
        # - Dividend growth > 4.5% (1yr AND 5yr)
        # - Positive EPS growth (1yr AND 5yr)
        # - Positive revenue growth (1yr AND 5yr)
        # - Reasonable payout ratio (< 80%)
        self.results['Ideal_Profile'] = (
            (self.results['Dividend_Yield'] >= 2) &
            (self.results['Dividend_Yield'] <= 6) &
            (self.results['Div_Growth_1yr'].fillna(0) > 4.5) &
            (self.results['Div_Growth_5yr'].fillna(0) > 4.5) &
            (self.results['EPS_Growth_1yr'].fillna(0) > 0) &
            (self.results['EPS_Growth_5yr'].fillna(0) > 0) &
            (self.results['Revenue_Growth_1yr'].fillna(0) > 0) &
            (self.results['Revenue_Growth_5yr'].fillna(0) > 0) &
            (self.results['Payout_Ratio'].fillna(100) < 80)
        )

        # Calculate Graham Intrinsic Value: EPS × (8.5 + 2g)
        # This is the growth-based fair value estimate
        # For percentile rankings: missing growth defaults to 0%, negative EPS gets -100% margin
        if 'Trailing_EPS' in self.results.columns:
            def calc_graham_intrinsic(row):
                eps = row.get('Trailing_EPS')
                if pd.isna(eps) or eps <= 0:
                    return np.nan
                # Default missing growth to 0% (conservative)
                growth = row.get('EPS_Growth_5yr', 0)
                if pd.isna(growth):
                    growth = 0
                # Cap growth at 25% per Graham's conservative approach
                g = min(max(growth, 0), 25)
                return eps * (8.5 + 2 * g)
            self.results['Graham_Intrinsic'] = self.results.apply(calc_graham_intrinsic, axis=1)
        else:
            self.results['Graham_Intrinsic'] = np.nan

        # Calculate Graham Number: sqrt(22.5 × EPS × BVPS)
        # This is the maximum price a defensive investor should pay
        # 22.5 = 15 (max P/E) × 1.5 (max P/B)
        if 'Trailing_EPS' in self.results.columns and 'Book_Value' in self.results.columns:
            def calc_graham_number(row):
                eps = row.get('Trailing_EPS')
                bvps = row.get('Book_Value')
                if pd.isna(eps) or pd.isna(bvps) or eps <= 0 or bvps <= 0:
                    return np.nan
                return np.sqrt(22.5 * eps * bvps)
            self.results['Graham_Number'] = self.results.apply(calc_graham_number, axis=1)
        else:
            self.results['Graham_Number'] = np.nan

        # Calculate margins of safety for both Graham metrics
        # For percentile rankings: stocks without valid Graham values get -100% margin
        if 'Current_Price' in self.results.columns:
            # Margin for Graham Intrinsic Value
            self.results['Graham_Intrinsic_Margin'] = (
                (self.results['Graham_Intrinsic'] - self.results['Current_Price'])
                / self.results['Graham_Intrinsic'] * 100
            ).replace([np.inf, -np.inf], np.nan)
            # Fill NaN with -100% for stocks with negative/missing EPS (penalized in rankings)
            self.results['Graham_Intrinsic_Margin'] = self.results['Graham_Intrinsic_Margin'].fillna(-100)

            # Margin for Graham Number
            self.results['Graham_Number_Margin'] = (
                (self.results['Graham_Number'] - self.results['Current_Price'])
                / self.results['Graham_Number'] * 100
            ).replace([np.inf, -np.inf], np.nan)
            # Fill NaN with -100% for stocks with negative/missing EPS or Book Value (penalized in rankings)
            self.results['Graham_Number_Margin'] = self.results['Graham_Number_Margin'].fillna(-100)

        # Identify Graham undervalued stocks (25%+ margin of safety on Graham Number)
        if 'Graham_Number_Margin' in self.results.columns:
            self.results['Graham_Undervalued'] = self.results['Graham_Number_Margin'] >= 25
        elif 'Graham_Margin' in self.results.columns:
            self.results['Graham_Undervalued'] = self.results['Graham_Margin'] >= 25
        else:
            self.results['Graham_Undervalued'] = False

        # Identify Gordon undervalued stocks (15%+ margin of safety)
        if 'Gordon_Margin' in self.results.columns:
            self.results['Gordon_Undervalued'] = self.results['Gordon_Margin'] >= 15
        else:
            self.results['Gordon_Undervalued'] = False

        # Fill missing Distance to Default with penalty value for percentile rankings
        # Stocks without DD data (missing volatility/market cap) get penalized
        if 'Distance_to_Default' in self.results.columns:
            self.results['Distance_to_Default'] = self.results['Distance_to_Default'].fillna(-10)

        # Identify "Holy Grail" stocks (all three criteria)
        self.results['Holy_Grail'] = (
            self.results['Ideal_Profile'] &
            self.results['Graham_Undervalued'] &
            self.results['Gordon_Undervalued']
        )

        # Identify Dividend Aristocrats (25+ years) and Champions (10+ years)
        if 'Div_Streak_Years' in self.results.columns:
            self.results['Dividend_Aristocrat'] = self.results['Div_Streak_Years'] >= 25
            self.results['Dividend_Champion'] = self.results['Div_Streak_Years'] >= 10
        else:
            self.results['Dividend_Aristocrat'] = False
            self.results['Dividend_Champion'] = False

        print("✓ Scores calculated!\n")

    def calculate_percentiles(self):
        """Calculate Baseball Savant-style percentile rankings for key metrics"""
        print("📊 Calculating percentile rankings...\n")

        # Define metrics and whether higher is better
        # (column_name, display_name, higher_is_better)
        percentile_metrics = [
            ('Dividend_Yield', 'Div Yield', True),
            ('Div_Growth_5yr', 'Div Growth', True),
            ('Div_Growth_Std', 'Div Consistency', False),  # Lower std dev = more consistent = better
            ('EPS_Growth_5yr', 'EPS Growth', True),
            ('EPS_Growth_Std', 'EPS Consistency', False),  # Lower std dev = more consistent = better
            ('Revenue_Growth_5yr', 'Rev Growth', True),
            ('Payout_Ratio', 'Payout', False),  # Lower is better
            ('Debt_to_Equity', 'D/E Ratio', False),  # Lower is better
            ('Graham_Number_Margin', 'Graham', True),
            ('Gordon_Margin', 'Gordon', True),
            ('Div_Streak_Years', 'Streak Yrs', True),
            ('Distance_to_Default', 'Dist to Def', True),  # Higher = safer = better
        ]

        # Create percentile dataframe
        self.percentiles = pd.DataFrame()
        self.percentiles['Ticker'] = self.results['Ticker']
        self.percentiles['Company'] = self.results['Company']

        valid_metrics = []

        for col, display_name, higher_is_better in percentile_metrics:
            if col not in self.results.columns:
                continue

            valid_metrics.append((col, display_name, higher_is_better))

            # Calculate percentile rank (0-100)
            series = self.results[col].copy()

            if higher_is_better:
                # Higher values get higher percentiles
                # Fill NaN with very low value so they rank at bottom (low percentile)
                min_val = series.min()
                fill_val = min_val - 1 if pd.notna(min_val) else -999999
                series_filled = series.fillna(fill_val)
                percentile = series_filled.rank(pct=True) * 100
            else:
                # Lower values get higher percentiles (invert)
                # Fill NaN with very high value so they rank at bottom (low percentile after inversion)
                max_val = series.max()
                fill_val = max_val + 1 if pd.notna(max_val) else 999999
                series_filled = series.fillna(fill_val)
                percentile = (1 - series_filled.rank(pct=True)) * 100

            # Round to integers, ensure 0-100 range
            percentile = percentile.clip(0, 100).round(0).astype(int)
            self.percentiles[f'{display_name}_Pctl'] = percentile

        # Calculate overall percentile score (sum of all percentiles)
        pctl_cols = [col for col in self.percentiles.columns if col.endswith('_Pctl')]
        self.percentiles['Overall_Pctl'] = self.percentiles[pctl_cols].sum(axis=1)

        # Sort by overall percentile (highest first)
        self.percentiles = self.percentiles.sort_values('Overall_Pctl', ascending=False).reset_index(drop=True)

        # Store valid metrics for later use
        self.percentile_metrics = valid_metrics

        print("✓ Percentile rankings calculated!\n")

    def print_summary(self):
        """Print beautiful command-line summary"""
        print("=" * 80)
        print("          DIVIDEND GROWTH & VALUE ANALYSIS RESULTS")
        print("          Triple-Lens Investment Analysis")
        print("=" * 80)
        print()

        # Overall Statistics
        print("📈 PORTFOLIO OVERVIEW")
        print("-" * 80)
        print(f"Total Stocks Analyzed:        {len(self.results)}")
        print(f"Ideal Profile Stocks:         {self.results['Ideal_Profile'].sum()} "
              f"(div growth >4.5%, all growth +, payout <80%)")

        if 'Graham_Undervalued' in self.results.columns:
            print(f"Graham Undervalued:           {self.results['Graham_Undervalued'].sum()} "
                  f"(25%+ margin of safety)")

        if 'Gordon_Undervalued' in self.results.columns:
            print(f"Gordon Undervalued:           {self.results['Gordon_Undervalued'].sum()} "
                  f"(15%+ margin of safety)")

        if 'Holy_Grail' in self.results.columns:
            holy_grail_count = self.results['Holy_Grail'].sum()
            print(f"Holy Grail Stocks:            {holy_grail_count} "
                  f"(meets ALL three criteria)")

        if 'Buyback_Yield' in self.results.columns:
            buyback_count = (self.results['Buyback_Yield'] > 0).sum()
            print(f"Active Buyback Programs:      {buyback_count} "
                  f"(positive buyback yield)")

        if 'FCF_Coverage' in self.results.columns:
            strong_fcf_count = (self.results['FCF_Coverage'] >= 2.0).sum()
            print(f"Strong FCF Coverage:          {strong_fcf_count} "
                  f"(2x+ coverage)")

        if 'Dividend_Aristocrat' in self.results.columns:
            aristocrat_count = self.results['Dividend_Aristocrat'].sum()
            champion_count = self.results['Dividend_Champion'].sum()
            print(f"Dividend Aristocrats:         {aristocrat_count} "
                  f"(25+ years)")
            print(f"Dividend Champions:           {champion_count} "
                  f"(10+ years)")

        if 'Distance_to_Default' in self.results.columns:
            valid_dd = self.results[self.results['Distance_to_Default'] > -10]
            if len(valid_dd) > 0:
                very_safe = (valid_dd['Distance_to_Default'] >= 3.0).sum()
                high_risk = (valid_dd['Distance_to_Default'] < 1.0).sum()
                print(f"Credit Risk - Very Safe:      {very_safe} "
                      f"(DD >= 3.0)")
                print(f"Credit Risk - High Risk:      {high_risk} "
                      f"(DD < 1.0)")

        print(f"\nAverage Dividend Yield:       {self.results['Dividend_Yield'].mean():.2f}%")
        print(f"Average Div Growth (5yr):     {self.results['Div_Growth_5yr'].mean():.2f}%")
        print(f"Average Payout Ratio:         {self.results['Payout_Ratio'].mean():.1f}%")

        if 'Debt_to_Equity' in self.results.columns:
            print(f"Average Debt-to-Equity:       {self.results['Debt_to_Equity'].mean():.1f}")

        print()

        # Holy Grail Stocks (if any)
        if 'Holy_Grail' in self.results.columns:
            holy_grail_stocks = self.results[self.results['Holy_Grail']]
            if len(holy_grail_stocks) > 0:
                print("💎 HOLY GRAIL STOCKS (Growth + Graham + Gordon)")
                print("=" * 80)
                print(f"{'Ticker':<8}{'Price':<10}{'Yield':<8}{'Div Gr':<9}{'Streak':<8}{'Graham':<10}{'Gordon':<10}{'D/E'}")
                print("-" * 80)

                for idx, row in holy_grail_stocks.iterrows():
                    price = f"${row['Current_Price']:.2f}" if pd.notna(row.get('Current_Price')) else "N/A"
                    streak = f"{int(row['Div_Streak_Years'])}yr" if pd.notna(row.get('Div_Streak_Years')) else "N/A"
                    graham_margin = f"+{row['Graham_Number_Margin']:.0f}%" if pd.notna(row.get('Graham_Number_Margin')) else "N/A"
                    gordon_margin = f"+{row['Gordon_Margin']:.0f}%" if pd.notna(row.get('Gordon_Margin')) else "N/A"
                    de = f"{row['Debt_to_Equity']:.0f}" if pd.notna(row.get('Debt_to_Equity')) else "N/A"

                    print(f"{row['Ticker']:<8}{price:<10}"
                          f"{row['Dividend_Yield']:.2f}%  "
                          f"{row['Div_Growth_5yr']:.1f}%    "
                          f"{streak:<8}"
                          f"{graham_margin:<10}{gordon_margin:<10}{de}")
                print()

        # Top 10 Stocks by Score
        print("🏆 TOP 10 DIVIDEND GROWTH STOCKS (by Total Score)")
        print("-" * 80)
        print(f"{'Rank':<6}{'Ticker':<8}{'Company':<20}{'Score':<8}{'Yield':<8}{'5yr Gr':<8}{'Status'}")
        print("-" * 80)

        for idx, row in self.results.head(10).iterrows():
            status = ""
            if row.get('Holy_Grail', False):
                status = "💎 Holy Grail"
            elif row.get('Ideal_Profile', False):
                status = "⭐ Ideal"

            print(f"{idx+1:<6}{row['Ticker']:<8}{row['Company'][:19]:<20}"
                  f"{row['Total_Score']:.2f}  "
                  f"{row['Dividend_Yield']:.2f}%  "
                  f"{row['Div_Growth_5yr']:.1f}%  "
                  f"{status}")
        print()

        # Graham Value Analysis
        if 'Graham_Number' in self.results.columns:
            graham_stocks = self.results[
                self.results['Graham_Number_Margin'].notna() &
                (self.results['Graham_Number_Margin'] >= 20)
            ].sort_values('Graham_Number_Margin', ascending=False)
            if len(graham_stocks) > 0:
                print("🎯 BEN GRAHAM VALUE OPPORTUNITIES (20%+ Margin of Safety)")
                print("-" * 95)
                print(f"{'Ticker':<8}{'Price':<10}{'Intrinsic':<12}{'Graham #':<12}{'Margin':<10}{'P/B':<8}{'EPS':<8}{'BVPS'}")
                print(f"{'':8}{'':10}{'EPS×(8.5+2g)':<12}{'√22.5×E×B':<12}{'':10}{'':8}{'':8}")
                print("-" * 95)

                for idx, row in graham_stocks.head(10).iterrows():
                    price = f"${row['Current_Price']:.2f}" if pd.notna(row.get('Current_Price')) else "N/A"
                    intrinsic = f"${row['Graham_Intrinsic']:.2f}" if pd.notna(row.get('Graham_Intrinsic')) else "N/A"
                    graham_num = f"${row['Graham_Number']:.2f}" if pd.notna(row.get('Graham_Number')) else "N/A"
                    margin = f"+{row['Graham_Number_Margin']:.0f}%" if pd.notna(row.get('Graham_Number_Margin')) else "N/A"
                    pb = f"{row['Price_to_Book']:.2f}" if pd.notna(row.get('Price_to_Book')) else "N/A"
                    eps = f"${row['Trailing_EPS']:.2f}" if pd.notna(row.get('Trailing_EPS')) else "N/A"
                    bvps = f"${row['Book_Value']:.2f}" if pd.notna(row.get('Book_Value')) else "N/A"

                    print(f"{row['Ticker']:<8}{price:<10}{intrinsic:<12}{graham_num:<12}"
                          f"{margin:<10}{pb:<8}{eps:<8}{bvps}")
                print()

        # Gordon Growth Analysis
        if 'Gordon_Value' in self.results.columns:
            gordon_stocks = self.results[self.results['Gordon_Margin'] >= 15].sort_values('Gordon_Margin', ascending=False)
            if len(gordon_stocks) > 0:
                print("📊 GORDON GROWTH MODEL OPPORTUNITIES (15%+ Margin of Safety)")
                print("-" * 80)
                print(f"{'Ticker':<8}{'Price':<10}{'Gordon':<10}{'Margin':<10}{'Yield':<8}{'Div Gr':<8}{'Payout'}")
                print("-" * 80)

                for idx, row in gordon_stocks.head(10).iterrows():
                    price = f"${row['Current_Price']:.2f}" if pd.notna(row.get('Current_Price')) else "N/A"
                    gordon = f"${row['Gordon_Value']:.2f}" if pd.notna(row.get('Gordon_Value')) else "N/A"
                    margin = f"+{row['Gordon_Margin']:.0f}%" if pd.notna(row.get('Gordon_Margin')) else "N/A"
                    payout = f"{row['Payout_Ratio']:.0f}%" if pd.notna(row.get('Payout_Ratio')) else "N/A"

                    print(f"{row['Ticker']:<8}{price:<10}{gordon:<10}{margin:<10}"
                          f"{row['Dividend_Yield']:.2f}%  "
                          f"{row['Div_Growth_5yr']:.1f}%  "
                          f"{payout}")
                print()

        # Buyback Analysis
        if 'Buyback_Yield' in self.results.columns:
            buyback_stocks = self.results[
                self.results['Buyback_Yield'].notna() &
                (self.results['Buyback_Yield'] > 0)
            ].sort_values('Buyback_Yield', ascending=False)

            if len(buyback_stocks) > 0:
                print("💰 TOP BUYBACK STOCKS (by Buyback Yield)")
                print("-" * 80)
                print(f"{'Ticker':<8}{'Buyback':<10}{'Mkt Cap':<12}{'Shares':<10}{'Price':<10}{'Yield':<8}{'Score'}")
                print(f"{'':8}{'Yield':10}{'($B)':12}{'Chg %':10}{'':10}{'%':8}{'':5}")
                print("-" * 80)

                for idx, row in buyback_stocks.head(10).iterrows():
                    buyback_yield = f"{row['Buyback_Yield']:.2f}%" if pd.notna(row.get('Buyback_Yield')) else "N/A"
                    market_cap = f"${row['Market_Cap']/1e9:.2f}B" if pd.notna(row.get('Market_Cap')) else "N/A"
                    shares_chg = f"{row['Shares_Change']:.1f}%" if pd.notna(row.get('Shares_Change')) else "N/A"
                    price = f"${row['Current_Price']:.2f}" if pd.notna(row.get('Current_Price')) else "N/A"
                    div_yield = f"{row['Dividend_Yield']:.2f}%" if pd.notna(row.get('Dividend_Yield')) else "N/A"
                    score = f"{row['Total_Score']:.1f}" if pd.notna(row.get('Total_Score')) else "N/A"

                    print(f"{row['Ticker']:<8}{buyback_yield:<10}{market_cap:<12}{shares_chg:<10}"
                          f"{price:<10}{div_yield:<8}{score}")
                print()

        # Free Cash Flow Analysis
        if 'FCF_Coverage' in self.results.columns:
            # Filter for stocks with strong FCF coverage (2x or higher)
            strong_fcf = self.results[
                self.results['FCF_Coverage'].notna() &
                (self.results['FCF_Coverage'] >= 2.0)
            ].sort_values('FCF_Coverage', ascending=False)

            if len(strong_fcf) > 0:
                print("💵 STRONG FREE CASH FLOW COVERAGE (2x+ FCF/Dividends)")
                print("-" * 80)
                print(f"{'Ticker':<8}{'FCF Cov':<10}{'FCF/Sh':<12}{'Div/Sh':<10}{'Yield':<8}{'Payout':<8}{'Score'}")
                print(f"{'':8}{'(x)':10}{'($)':12}{'($)':10}{'(%)':8}{'(%)':8}{'':5}")
                print("-" * 80)

                for idx, row in strong_fcf.head(15).iterrows():
                    fcf_cov = f"{row['FCF_Coverage']:.2f}x" if pd.notna(row.get('FCF_Coverage')) else "N/A"
                    fcf_per_share = f"${row['FCF_Per_Share']:.2f}" if pd.notna(row.get('FCF_Per_Share')) else "N/A"

                    # Calculate dividend per share from yield and price
                    div_per_share = "N/A"
                    if pd.notna(row.get('Dividend_Yield')) and pd.notna(row.get('Current_Price')):
                        div_ps = (row['Dividend_Yield'] / 100) * row['Current_Price']
                        div_per_share = f"${div_ps:.2f}"

                    div_yield = f"{row['Dividend_Yield']:.2f}%" if pd.notna(row.get('Dividend_Yield')) else "N/A"
                    payout = f"{row['Payout_Ratio']:.0f}%" if pd.notna(row.get('Payout_Ratio')) else "N/A"
                    score = f"{row['Total_Score']:.1f}" if pd.notna(row.get('Total_Score')) else "N/A"

                    print(f"{row['Ticker']:<8}{fcf_cov:<10}{fcf_per_share:<12}{div_per_share:<10}"
                          f"{div_yield:<8}{payout:<8}{score}")
                print()

        # Credit Risk Analysis (Distance to Default)
        if 'Distance_to_Default' in self.results.columns:
            # Filter for stocks with valid DD values (excluding penalty values)
            valid_dd = self.results[
                self.results['Distance_to_Default'].notna() &
                (self.results['Distance_to_Default'] > -99)
            ].sort_values('Distance_to_Default', ascending=False)

            if len(valid_dd) > 0:
                print("🛡️  CREDIT RISK ANALYSIS (Distance to Default - Merton Model)")
                print("-" * 85)
                print(f"{'Ticker':<8}{'DD':<8}{'Risk':<12}{'Volatility':<12}{'Total Debt':<14}{'D/E':<10}{'Score'}")
                print(f"{'':8}{'':8}{'':12}{'(%)':12}{'($B)':14}{'':10}{'':5}")
                print("-" * 85)

                for idx, row in valid_dd.head(15).iterrows():
                    dd = row['Distance_to_Default']
                    dd_str = f"{dd:.2f}" if pd.notna(dd) else "N/A"

                    # Risk classification
                    if dd >= 3.0:
                        risk = "Very Safe"
                    elif dd >= 2.0:
                        risk = "Safe"
                    elif dd >= 1.0:
                        risk = "Moderate"
                    else:
                        risk = "High Risk"

                    vol = f"{row['Equity_Volatility']:.1f}%" if pd.notna(row.get('Equity_Volatility')) else "N/A"

                    # Format debt in billions
                    debt = row.get('Total_Debt', 0)
                    if pd.notna(debt) and debt > 0:
                        debt_str = f"${debt/1e9:.1f}B"
                    else:
                        debt_str = "No debt"

                    de = f"{row['Debt_to_Equity']:.0f}" if pd.notna(row.get('Debt_to_Equity')) else "N/A"
                    score = f"{row['Total_Score']:.1f}" if pd.notna(row.get('Total_Score')) else "N/A"

                    print(f"{row['Ticker']:<8}{dd_str:<8}{risk:<12}{vol:<12}{debt_str:<14}{de:<10}{score}")
                print()

        # Ideal Profile Stocks
        ideal_stocks = self.results[self.results['Ideal_Profile']]
        if len(ideal_stocks) > 0:
            print("⭐ IDEAL PROFILE STOCKS (Div Growth >4.5%, All Growth Positive, Payout <80%)")
            print("-" * 80)
            print(f"{'Ticker':<8}{'Company':<20}{'Yield':<8}{'Div Gr':<8}{'EPS Gr':<8}{'Payout':<8}{'Score'}")
            print("-" * 80)

            for idx, row in ideal_stocks.head(15).iterrows():
                eps_gr = f"{row['EPS_Growth_5yr']:.1f}%" if pd.notna(row.get('EPS_Growth_5yr')) else "N/A"

                print(f"{row['Ticker']:<8}{row['Company'][:19]:<20}"
                      f"{row['Dividend_Yield']:.2f}%  "
                      f"{row['Div_Growth_5yr']:.1f}%  "
                      f"{eps_gr:<8}"
                      f"{row['Payout_Ratio']:.1f}%  "
                      f"{row['Total_Score']:.1f}")
            print()

        # Dividend Aristocrats and Champions
        if 'Dividend_Aristocrat' in self.results.columns:
            aristocrats = self.results[self.results['Dividend_Aristocrat']].sort_values('Div_Streak_Years', ascending=False)
            if len(aristocrats) > 0:
                print(f"👑 DIVIDEND ARISTOCRATS (25+ Year Streak) - {len(aristocrats)} stocks")
                print("-" * 80)
                print(f"{'Ticker':<8}{'Company':<25}{'Streak':<10}{'Yield':<8}{'5yr Gr':<8}{'D/E'}")
                print("-" * 80)

                for idx, row in aristocrats.head(10).iterrows():
                    streak = f"{int(row['Div_Streak_Years'])} years" if pd.notna(row.get('Div_Streak_Years')) else "N/A"
                    de = f"{row['Debt_to_Equity']:.0f}" if pd.notna(row.get('Debt_to_Equity')) else "N/A"

                    print(f"{row['Ticker']:<8}{row['Company'][:24]:<25}{streak:<10}"
                          f"{row['Dividend_Yield']:.2f}%  "
                          f"{row['Div_Growth_5yr']:.1f}%  "
                          f"{de}")
                print()

        # High Growth Stocks
        high_growth = self.results[self.results['Div_Growth_5yr'] >= 10]
        if len(high_growth) > 0:
            print(f"🚀 HIGH GROWTH STOCKS (10%+ Dividend Growth) - {len(high_growth)} stocks")
            print("-" * 80)
            for idx, row in high_growth.head(10).iterrows():
                print(f"  {row['Ticker']:<8}{row['Company'][:30]:<32}"
                      f"Div Growth: {row['Div_Growth_5yr']:.1f}%")
            print()

        # Percentile Rankings (Baseball Savant Style)
        if hasattr(self, 'percentiles') and len(self.percentiles) > 0:
            print("📈 TOP 10 PERCENTILE RANKINGS (Baseball Savant Style)")
            print("-" * 100)

            # Get percentile column names (without _Pctl suffix for display)
            pctl_cols = [col for col in self.percentiles.columns if col.endswith('_Pctl')]
            display_names = [col.replace('_Pctl', '') for col in pctl_cols]

            # Print header
            header = f"{'Rank':<5}{'Ticker':<8}"
            for name in display_names:
                header += f"{name[:8]:<9}"
            print(header)
            print("-" * 100)

            # Print top 10 stocks
            for idx, row in self.percentiles.head(10).iterrows():
                line = f"{idx+1:<5}{row['Ticker']:<8}"
                for col in pctl_cols:
                    val = row[col]
                    if pd.notna(val):
                        line += f"{int(val):<9}"
                    else:
                        line += f"{'--':<9}"
                print(line)
            print()
            print(f"  💡 Overall score is sum of all percentiles (max = {len(pctl_cols) * 100})")
            print()

        # Key Insights
        print("💡 KEY INSIGHTS")
        print("-" * 80)

        best_stock = self.results.iloc[0]
        print(f"• Best Overall Score: {best_stock['Ticker']} ({best_stock['Company']})")
        print(f"  Score: {best_stock['Total_Score']:.2f}, "
              f"Yield: {best_stock['Dividend_Yield']:.2f}%, "
              f"Growth: {best_stock['Div_Growth_5yr']:.1f}%")

        highest_yield = self.results.nlargest(1, 'Dividend_Yield').iloc[0]
        print(f"\n• Highest Yield: {highest_yield['Ticker']} ({highest_yield['Dividend_Yield']:.2f}%)")

        highest_growth = self.results.nlargest(1, 'Div_Growth_5yr').iloc[0]
        print(f"• Highest Dividend Growth: {highest_growth['Ticker']} "
              f"({highest_growth['Div_Growth_5yr']:.1f}%)")

        if 'Graham_Number_Margin' in self.results.columns:
            # Exclude -100% penalty values (stocks without valid Graham data)
            valid_graham = self.results[self.results['Graham_Number_Margin'] > -100]
            if len(valid_graham) > 0:
                best_graham = valid_graham.nlargest(1, 'Graham_Number_Margin').iloc[0]
                print(f"• Best Graham Value: {best_graham['Ticker']} "
                      f"({best_graham['Graham_Number_Margin']:.0f}% margin of safety)")

        if 'Gordon_Margin' in self.results.columns:
            best_gordon = self.results.nlargest(1, 'Gordon_Margin').iloc[0]
            if pd.notna(best_gordon.get('Gordon_Margin')):
                print(f"• Best Gordon Value: {best_gordon['Ticker']} "
                      f"({best_gordon['Gordon_Margin']:.0f}% margin of safety)")

        if 'Distance_to_Default' in self.results.columns:
            # Exclude penalty values
            valid_dd = self.results[self.results['Distance_to_Default'] > -10]
            if len(valid_dd) > 0:
                safest_credit = valid_dd.nlargest(1, 'Distance_to_Default').iloc[0]
                print(f"• Lowest Credit Risk: {safest_credit['Ticker']} "
                      f"(DD: {safest_credit['Distance_to_Default']:.2f})")

        safest = self.results.nsmallest(1, 'Payout_Ratio').iloc[0]
        print(f"• Safest Payout: {safest['Ticker']} ({safest['Payout_Ratio']:.1f}% payout ratio)")

        print()
        print("=" * 80)
        print()

    def create_excel(self, output_file='dividend_analysis.xlsx'):
        """Create formatted Excel workbook with multiple sheets"""
        print(f"📝 Creating Excel workbook: {output_file}")

        wb = Workbook()

        # Styles
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        ideal_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
        holy_grail_fill = PatternFill(start_color="FFD700", end_color="FFD700", fill_type="solid")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # Sheet 1: Percentile Rankings (Baseball Savant style) - FIRST SHEET
        if hasattr(self, 'percentiles') and len(self.percentiles) > 0:
            ws_pctl = wb.active
            ws_pctl.title = "Percentile Rankings"
            self._populate_percentile_sheet(ws_pctl, border, header_fill, header_font)

        # Sheet 2: Full Ranking
        ws1 = wb.create_sheet("Full Ranking")

        display_cols = ['Ticker', 'Company', 'Total_Score', 'Current_Price',
                       'Dividend_Yield', 'Div_Growth_1yr', 'Div_Growth_5yr', 'Div_Streak_Years',
                       'EPS_Growth_5yr', 'Revenue_Growth_5yr',
                       'Payout_Ratio', 'Debt_to_Equity', 'FCF_Coverage', 'Graham_Number_Margin', 'Gordon_Margin',
                       'Ideal_Profile', 'Holy_Grail', 'Dividend_Aristocrat']

        # Only include columns that exist
        display_cols = [col for col in display_cols if col in self.results.columns]

        df_display = self.results[display_cols].copy()
        df_display.insert(0, 'Rank', range(1, len(df_display) + 1))

        for r_idx, row in enumerate(dataframe_to_rows(df_display, index=False, header=True), 1):
            for c_idx, value in enumerate(row, 1):
                cell = ws1.cell(row=r_idx, column=c_idx, value=value)
                cell.border = border

                if r_idx == 1:  # Header
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                elif r_idx > 1:
                    if 'Holy_Grail' in display_cols and df_display.iloc[r_idx-2].get('Holy_Grail', False):
                        cell.fill = holy_grail_fill
                    elif 'Ideal_Profile' in display_cols and df_display.iloc[r_idx-2].get('Ideal_Profile', False):
                        cell.fill = ideal_fill

                    # Number formatting
                    if c_idx >= 3:
                        cell.number_format = '0.00'

        # Adjust column widths
        ws1.column_dimensions['A'].width = 8
        ws1.column_dimensions['B'].width = 10
        ws1.column_dimensions['C'].width = 25
        for i in range(4, len(display_cols) + 2):
            ws1.column_dimensions[chr(64 + i)].width = 12

        # Sheet 2: Holy Grail Stocks
        if 'Holy_Grail' in self.results.columns:
            holy_grail_stocks = self.results[self.results['Holy_Grail']].copy()
            if len(holy_grail_stocks) > 0:
                self._create_sheet(wb, "Holy Grail", holy_grail_stocks, display_cols,
                                 border, header_fill, header_font, holy_grail_fill)

        # Sheet 3: Graham Value Analysis
        # Show stocks where Graham Number suggests undervaluation (20%+ margin)
        if 'Graham_Number_Margin' in self.results.columns:
            graham_stocks = self.results[
                self.results['Graham_Number_Margin'].notna() &
                (self.results['Graham_Number_Margin'] >= 20)
            ].sort_values('Graham_Number_Margin', ascending=False).copy()
            if len(graham_stocks) > 0:
                graham_cols = ['Ticker', 'Company', 'Current_Price',
                              'Graham_Intrinsic', 'Graham_Intrinsic_Margin',
                              'Graham_Number', 'Graham_Number_Margin',
                              'Trailing_EPS', 'Book_Value', 'Price_to_Book',
                              'Dividend_Yield', 'EPS_Growth_5yr']
                graham_cols = [col for col in graham_cols if col in self.results.columns]
                self._create_sheet(wb, "Graham Analysis", graham_stocks, graham_cols,
                                 border, header_fill, header_font)

        # Sheet 4: Gordon Growth Analysis
        if 'Gordon_Margin' in self.results.columns:
            gordon_stocks = self.results[self.results['Gordon_Margin'] >= 15].copy()
            if len(gordon_stocks) > 0:
                gordon_cols = ['Ticker', 'Company', 'Current_Price', 'Gordon_Value',
                              'Gordon_Margin', 'Price_to_Gordon', 'Dividend_Yield',
                              'Annual_Dividend', 'Div_Growth_5yr', 'Payout_Ratio']
                gordon_cols = [col for col in gordon_cols if col in self.results.columns]
                self._create_sheet(wb, "Gordon Analysis", gordon_stocks, gordon_cols,
                                 border, header_fill, header_font)

        # Sheet 5: Buyback Analysis
        if 'Buyback_Yield' in self.results.columns:
            # Filter for stocks with buyback data and positive buyback yield
            buyback_stocks = self.results[
                self.results['Buyback_Yield'].notna() &
                (self.results['Buyback_Yield'] > 0)
            ].copy()
            if len(buyback_stocks) > 0:
                # Sort by buyback yield (highest first)
                buyback_stocks = buyback_stocks.sort_values('Buyback_Yield', ascending=False)
                buyback_cols = ['Ticker', 'Company', 'Buyback_Yield', 'Market_Cap',
                               'Buyback_Amount', 'Shares_Change', 'Current_Price',
                               'Dividend_Yield', 'Total_Score']
                buyback_cols = [col for col in buyback_cols if col in self.results.columns]
                buyback_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
                self._create_sheet(wb, "Buyback Analysis", buyback_stocks, buyback_cols,
                                 border, header_fill, header_font, buyback_fill)

        # Sheet 6: Free Cash Flow Analysis
        if 'FCF_Coverage' in self.results.columns:
            # Filter for stocks with strong FCF coverage (2x or higher)
            fcf_stocks = self.results[
                self.results['FCF_Coverage'].notna() &
                (self.results['FCF_Coverage'] >= 2.0)
            ].copy()
            if len(fcf_stocks) > 0:
                # Sort by FCF coverage (highest first)
                fcf_stocks = fcf_stocks.sort_values('FCF_Coverage', ascending=False)
                fcf_cols = ['Ticker', 'Company', 'FCF_Coverage', 'FCF_Per_Share',
                           'Free_Cash_Flow', 'Operating_Cash_Flow', 'CapEx',
                           'Dividend_Yield', 'Payout_Ratio', 'Total_Score']
                fcf_cols = [col for col in fcf_cols if col in self.results.columns]
                fcf_fill = PatternFill(start_color="DEEBF7", end_color="DEEBF7", fill_type="solid")
                self._create_sheet(wb, "FCF Analysis", fcf_stocks, fcf_cols,
                                 border, header_fill, header_font, fcf_fill)

        # Sheet 7: Credit Risk Analysis (Distance to Default)
        if 'Distance_to_Default' in self.results.columns:
            # Filter for stocks with valid DD values (excluding penalty values)
            credit_stocks = self.results[
                self.results['Distance_to_Default'].notna() &
                (self.results['Distance_to_Default'] > -99)
            ].copy()
            if len(credit_stocks) > 0:
                # Sort by Distance to Default (highest = safest first)
                credit_stocks = credit_stocks.sort_values('Distance_to_Default', ascending=False)
                credit_cols = ['Ticker', 'Company', 'Distance_to_Default', 'Equity_Volatility',
                              'Total_Debt', 'Short_Term_Debt', 'Long_Term_Debt',
                              'Market_Cap', 'Debt_to_Equity', 'Dividend_Yield', 'Total_Score']
                credit_cols = [col for col in credit_cols if col in self.results.columns]
                credit_fill = PatternFill(start_color="E2F0D9", end_color="E2F0D9", fill_type="solid")
                self._create_sheet(wb, "Credit Risk", credit_stocks, credit_cols,
                                 border, header_fill, header_font, credit_fill)

        # Sheet 8: Dividend Aristocrats
        if 'Dividend_Aristocrat' in self.results.columns:
            aristocrats = self.results[self.results['Dividend_Aristocrat']].copy()
            if len(aristocrats) > 0:
                aristocrat_cols = ['Ticker', 'Company', 'Div_Streak_Years', 'Dividend_Yield',
                                  'Div_Growth_5yr', 'Payout_Ratio', 'Debt_to_Equity',
                                  'Current_Price', 'Total_Score']
                aristocrat_cols = [col for col in aristocrat_cols if col in self.results.columns]
                aristocrat_fill = PatternFill(start_color="FFD966", end_color="FFD966", fill_type="solid")
                self._create_sheet(wb, "Dividend Aristocrats", aristocrats, aristocrat_cols,
                                 border, header_fill, header_font, aristocrat_fill)

        # Sheet 7: Ideal Profile Only
        ideal_stocks = self.results[self.results['Ideal_Profile']].copy()
        if len(ideal_stocks) > 0:
            self._create_sheet(wb, "Ideal Profile", ideal_stocks, display_cols,
                             border, header_fill, header_font, ideal_fill)

        # Sheet 8: High Growth (10%+)
        high_growth = self.results[self.results['Div_Growth_5yr'] >= 10].copy()
        if len(high_growth) > 0:
            self._create_sheet(wb, "High Growth", high_growth, display_cols,
                             border, header_fill, header_font)

        # Sheet 12: Methodology
        self._create_methodology_sheet(wb)

        # Save workbook
        wb.save(output_file)
        print(f"✓ Excel file created: {output_file}")
        print(f"  • {len([ws for ws in wb.worksheets])} sheets included")
        print()

    def _create_sheet(self, wb, sheet_name, data, columns, border, header_fill,
                     header_font, row_fill=None):
        """Helper to create an Excel sheet"""
        ws = wb.create_sheet(sheet_name)
        data_display = data[columns].copy()
        data_display.insert(0, 'Rank', range(1, len(data_display) + 1))

        for r_idx, row in enumerate(dataframe_to_rows(data_display, index=False, header=True), 1):
            for c_idx, value in enumerate(row, 1):
                cell = ws.cell(row=r_idx, column=c_idx, value=value)
                cell.border = border

                if r_idx == 1:
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                else:
                    if row_fill:
                        cell.fill = row_fill
                    if c_idx >= 3:
                        cell.number_format = '0.00'

        # Adjust column widths
        for i in range(1, len(columns) + 2):
            col_letter = chr(64 + i)
            if i <= 3:
                ws.column_dimensions[col_letter].width = 12 if i == 1 else (10 if i == 2 else 25)
            else:
                ws.column_dimensions[col_letter].width = 12

    def _populate_percentile_sheet(self, ws, border, header_fill, header_font):
        """Populate a worksheet with Baseball Savant-style percentile rankings and color gradients"""
        # Add rank column
        df_display = self.percentiles.copy()
        df_display.insert(0, 'Rank', range(1, len(df_display) + 1))

        # Write data to sheet
        for r_idx, row in enumerate(dataframe_to_rows(df_display, index=False, header=True), 1):
            for c_idx, value in enumerate(row, 1):
                cell = ws.cell(row=r_idx, column=c_idx, value=value)
                cell.border = border
                cell.alignment = Alignment(horizontal='center', vertical='center')

                if r_idx == 1:  # Header row
                    cell.fill = header_fill
                    cell.font = header_font
                else:
                    # Make percentile values integers
                    if c_idx >= 4 and isinstance(value, (int, float)):
                        cell.number_format = '0'

        # Apply direct cell coloring for percentile columns (Numbers-compatible)
        # Blue (low) -> Yellow (mid) -> Red (high) gradient
        num_rows = len(df_display)

        for col_idx, col_name in enumerate(df_display.columns):
            if col_name.endswith('_Pctl'):
                for row_idx in range(2, num_rows + 2):  # Skip header row
                    cell = ws.cell(row=row_idx, column=col_idx + 1)
                    if cell.value is not None and isinstance(cell.value, (int, float)):
                        fill_color = self._get_percentile_color(cell.value)
                        cell.fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")

        # Set column widths
        ws.column_dimensions['A'].width = 6   # Rank
        ws.column_dimensions['B'].width = 8   # Ticker
        ws.column_dimensions['C'].width = 20  # Company

        # Percentile columns
        for i in range(4, len(df_display.columns) + 1):
            col_letter = self._get_column_letter(i)
            ws.column_dimensions[col_letter].width = 11

        # Freeze the header row and ticker/company columns
        ws.freeze_panes = 'D2'

    def _get_column_letter(self, col_num):
        """Convert column number to Excel letter (1=A, 2=B, etc.)"""
        result = ""
        while col_num > 0:
            col_num, remainder = divmod(col_num - 1, 26)
            result = chr(65 + remainder) + result
        return result

    def _get_percentile_color(self, value):
        """Get hex color for percentile value (0-100) using blue-yellow-red gradient"""
        # Clamp value to 0-100
        value = max(0, min(100, value))

        # Colors: Blue (5A8AC6) -> Yellow (FFEB84) -> Red (F8696B)
        if value <= 50:
            # Interpolate blue to yellow (0-50)
            ratio = value / 50
            r = int(0x5A + (0xFF - 0x5A) * ratio)
            g = int(0x8A + (0xEB - 0x8A) * ratio)
            b = int(0xC6 + (0x84 - 0xC6) * ratio)
        else:
            # Interpolate yellow to red (50-100)
            ratio = (value - 50) / 50
            r = int(0xFF + (0xF8 - 0xFF) * ratio)
            g = int(0xEB + (0x69 - 0xEB) * ratio)
            b = int(0x84 + (0x6B - 0x84) * ratio)

        return f"{r:02X}{g:02X}{b:02X}"

    def _create_methodology_sheet(self, wb):
        """Create methodology explanation sheet"""
        ws = wb.create_sheet("Methodology")
        methodology = [
            ["DIVIDEND GROWTH & VALUE STOCK ANALYZER"],
            ["Triple-Lens Investment Analysis"],
            [""],
            ["INVESTMENT METHODOLOGIES"],
            [""],
            ["This analyzer combines three complementary investment approaches:"],
            [""],
            ["1. DIVIDEND TRIANGLE (Growth Quality)"],
            ["   • Dividend Growth (25% weight) - Primary focus on dividend increases"],
            ["     - Uses consistency-adjusted weighting of 1yr and 5yr growth"],
            ["     - Consistent growth (<5% diff): 50% 1yr / 50% 5yr weighting"],
            ["     - Inconsistent growth (>25% diff): 10% 1yr / 90% 5yr weighting"],
            ["     - Penalizes erratic/volatile dividends (favors steady growth)"],
            ["   • Earnings Growth (20% weight) - Sustainability of dividends"],
            ["   • Revenue Growth (15% weight) - Foundation for future growth"],
            ["   • Dividend Yield (15% weight) - Current income generation"],
            ["   • Payout Safety (15% weight) - Payout ratio (50%) + Debt-to-Equity (25%) + FCF Coverage (25%)"],
            ["   • Sustainability (10% weight) - Overall consistency"],
            [""],
            ["2. BEN GRAHAM VALUE INVESTING"],
            ["   Two complementary Graham valuations:"],
            [""],
            ["   GRAHAM INTRINSIC VALUE: EPS × (8.5 + 2g)"],
            ["   • Growth-based fair value estimate"],
            ["   • 8.5 = P/E for a no-growth company"],
            ["   • 2g = Growth premium (g = 5-year EPS growth rate, capped at 25%)"],
            ["   • Best for: Estimating fair value based on earnings power"],
            [""],
            ["   GRAHAM NUMBER: √(22.5 × EPS × Book Value)"],
            ["   • Maximum price a defensive investor should pay"],
            ["   • 22.5 = 15 (max P/E) × 1.5 (max P/B)"],
            ["   • Margin of Safety: 25%+ discount to Graham Number (ideal)"],
            ["   • Best for: Asset-heavy businesses (industrials, utilities, financials)"],
            [""],
            ["3. GORDON GROWTH MODEL (Dividend-Based)"],
            ["   • Formula: V = D₁ / (r - g)"],
            ["   • Values stocks based on perpetual dividend stream"],
            ["   • Required Return: 10% equity hurdle rate"],
            ["   • Best for: Stable, mature dividend aristocrats"],
            [""],
            ["FREE CASH FLOW ANALYSIS"],
            [""],
            ["Free Cash Flow = Operating Cash Flow - Capital Expenditures"],
            [""],
            ["Key Metrics:"],
            ["   • FCF Coverage Ratio = Free Cash Flow / Dividends Paid"],
            ["   • Strong Coverage: 2x or higher (FCF covers dividends 2+ times)"],
            ["   • Healthy Coverage: 1.5x - 2x (adequate room for dividend sustainability)"],
            ["   • Weak Coverage: Below 1.5x (potential dividend risk)"],
            [""],
            ["Why FCF Matters:"],
            ["   • Shows actual cash available after maintaining/growing the business"],
            ["   • More reliable than earnings (harder to manipulate)"],
            ["   • High FCF coverage = sustainable dividend with room to grow"],
            ["   • Low FCF coverage = dividend may be at risk in downturn"],
            [""],
            ["PERCENTILE RANKINGS (Baseball Savant Style)"],
            [""],
            ["Inspired by MLB's Baseball Savant, this view shows how each stock ranks"],
            ["relative to all others in your watchlist across key metrics."],
            [""],
            ["Metrics Included:"],
            ["   • Dividend Yield - Current income (higher = better)"],
            ["   • Dividend Growth - 5-year dividend CAGR (higher = better)"],
            ["   • Div Consistency - Std dev of annual div growth (LOWER = better, inverted)"],
            ["   • EPS Growth - 5-year earnings growth (higher = better)"],
            ["   • EPS Consistency - Std dev of annual EPS growth (LOWER = better, inverted)"],
            ["   • Revenue Growth - 5-year revenue growth (higher = better)"],
            ["   • Payout Ratio - Dividend sustainability (LOWER = better, inverted)"],
            ["   • Debt-to-Equity - Financial leverage (LOWER = better, inverted)"],
            ["   • Graham Margin - Ben Graham upside (higher = better)"],
            ["   • Gordon Margin - Gordon Growth upside (higher = better)"],
            ["   • Streak Years - Consecutive dividend increases (higher = better)"],
            [""],
            ["Consistency Metrics Explained:"],
            ["   • Measures how stable/predictable growth has been year-over-year"],
            ["   • Low std dev = consistent growth (e.g., KO with 4%, 5%, 4%, 5%)"],
            ["   • High std dev = erratic growth (e.g., CALM with -50%, +100%, -30%)"],
            ["   • Helps identify stocks with reliable, predictable dividend/earnings growth"],
            [""],
            ["Color Coding:"],
            ["   • Blue (0-33) - Below average, potential concern"],
            ["   • Yellow (34-66) - Average, middle of the pack"],
            ["   • Red (67-100) - Above average, elite strength"],
            [""],
            ["Overall Score: Sum of all percentiles (max 1100 for 11 metrics)"],
            ["Higher overall scores indicate stocks that excel across multiple dimensions."],
            [""],
            ["STOCK CLASSIFICATIONS"],
            [""],
            ["💎 HOLY GRAIL STOCKS (The Ultimate)"],
            ["   • Meets ALL Ideal Profile criteria (see below)"],
            ["   • Graham Margin: 25%+ undervalued"],
            ["   • Gordon Margin: 15%+ undervalued"],
            ["   These stocks combine quality growth, strong fundamentals, AND deep value!"],
            [""],
            ["⭐ IDEAL PROFILE (Comprehensive Quality Focus)"],
            ["   • Dividend Yield: 2-6%"],
            ["   • Dividend Growth: >4.5% (1-year AND 5-year)"],
            ["   • EPS Growth: Positive (1-year AND 5-year)"],
            ["   • Revenue Growth: Positive (1-year AND 5-year)"],
            ["   • Payout Ratio: <80% (sustainable dividend)"],
            ["   High-quality stocks with consistent growth across all metrics"],
            [""],
            ["🎯 GRAHAM UNDERVALUED (Value Focus)"],
            ["   • Margin of Safety: 25%+ below Graham intrinsic value"],
            ["   • Focus on earnings-based valuation"],
            [""],
            ["📊 GORDON UNDERVALUED (Dividend Value Focus)"],
            ["   • Margin of Safety: 15%+ below Gordon intrinsic value"],
            ["   • Focus on dividend stream valuation"],
            [""],
            ["🚀 HIGH GROWTH"],
            ["   • Dividend Growth: 10%+ (5-year)"],
            ["   • Fastest growing dividends"],
            [""],
            ["👑 DIVIDEND ARISTOCRATS"],
            ["   • Dividend Streak: 25+ consecutive years of increases"],
            ["   • Elite dividend consistency and reliability"],
            [""],
            ["🏅 DIVIDEND CHAMPIONS"],
            ["   • Dividend Streak: 10+ consecutive years of increases"],
            ["   • Strong dividend growth track record"],
            [""],
            ["SCORE INTERPRETATION"],
            [""],
            ["Total Score (Dividend Triangle):"],
            ["• 80-100: Exceptional - Best dividend growth prospects"],
            ["• 70-79: Excellent - Strong all-around performers"],
            ["• 60-69: Good - Solid dividend growth candidates"],
            ["• 50-59: Fair - Consider for specific needs"],
            ["• Below 50: Weak - May have concerns"],
            [""],
            ["INVESTMENT PHILOSOPHY"],
            [""],
            ["The triple-lens approach provides:"],
            ["• Downside Protection - Multiple valuation models reduce risk"],
            ["• Income Generation - Focus on current dividends"],
            ["• Growth Potential - Emphasis on increasing dividends"],
            ["• Value Discipline - Only buy at attractive prices"],
            [""],
            ["Goal: Build a portfolio that provides increasing income over time"],
            ["while avoiding overpaying for stocks."],
            [""],
            [f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}"],
        ]

        for r_idx, row in enumerate(methodology, 1):
            cell = ws.cell(row=r_idx, column=1, value=row[0])
            if r_idx in [1, 4, 26, 50, 59]:
                cell.font = Font(bold=True, size=14)
            elif "💎" in row[0] or "⭐" in row[0] or "🎯" in row[0] or "📊" in row[0] or "🚀" in row[0]:
                cell.font = Font(bold=True, size=12)
            cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)

        ws.column_dimensions['A'].width = 90

def main():
    """Main execution function"""
    print()
    print("=" * 80)
    print("           DIVIDEND GROWTH & VALUE STOCK ANALYZER")
    print("           Triple-Lens Investment Analysis")
    print("           Dividend Triangle + Graham + Gordon")
    print("=" * 80)
    print()

    # Check for input file
    if len(sys.argv) > 1:
        csv_file = sys.argv[1]
    else:
        csv_file = 'stock_data.csv'
        print(f"No file specified, using default: {csv_file}")
        print()

    # Run analysis
    analyzer = DividendAnalyzer(csv_file)
    analyzer.calculate_scores()
    analyzer.calculate_percentiles()
    analyzer.print_summary()

    # Create Excel output
    output_file = 'dividend_analysis.xlsx'
    if len(sys.argv) > 2:
        output_file = sys.argv[2]

    analyzer.create_excel(output_file)

    print("✅ Analysis complete!")
    print(f"   Results saved to: {output_file}")
    print()

if __name__ == "__main__":
    main()
