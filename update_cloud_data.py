
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd
import yfinance as yf


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "cloud"

PRICES_FILE = DATA_DIR / "master_prices.csv"
SUMMARY_FILE = DATA_DIR / "master_summary.csv"

TICKERS = [
    "HDFCBANK.NS",
    "ICICIBANK.NS",
    "SBIN.NS",
    "AXISBANK.NS",
    "KOTAKBANK.NS",
    "INDUSINDBK.NS",
    "BANKBARODA.NS",
    "CANBK.NS",
    "PNB.NS",
    "IDFCFIRSTB.NS",
    "AUBANK.NS",
    "FEDERALBNK.NS",
]

RISK_FREE_RATE = 0.06
TRADING_DAYS = 252

PRICE_COLUMNS = [
    "Date", "Stock", "Ticker", "Open", "High", "Low",
    "Close", "Adj_Close", "Volume", "Daily_Return",
    "Cumulative_Return", "Running_Peak", "Drawdown",
    "Rolling_Volatility_30D", "Rolling_Volatility_90D"
]


# --------------------------------------------------
# DOWNLOAD RECENT DATA
# --------------------------------------------------

def download_recent_data(stock_names):
    downloaded = []
    failed = []

    print("Downloading recent market data...")

    for ticker in TICKERS:
        try:
            df = yf.download(
                ticker,
                period="10d",
                auto_adjust=False,
                progress=False,
                threads=False
            )

            if df.empty:
                failed.append(ticker)
                continue

            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            required = [
                "Open", "High", "Low", "Close",
                "Adj Close", "Volume"
            ]

            if not all(col in df.columns for col in required):
                failed.append(ticker)
                continue

            df = df.reset_index()

            for _, row in df.iterrows():
                date = pd.Timestamp(row["Date"]).date()

                downloaded.append({
                    "Date": date,
                    "Stock": stock_names[ticker],
                    "Ticker": ticker,
                    "Open": row["Open"],
                    "High": row["High"],
                    "Low": row["Low"],
                    "Close": row["Close"],
                    "Adj_Close": row["Adj Close"],
                    "Volume": row["Volume"],
                })

            print(f"Downloaded: {ticker}")

        except Exception as exc:
            print(f"Download error for {ticker}: {exc}")
            failed.append(ticker)

        time.sleep(0.3)

    if not downloaded:
        print("No recent market data returned. Nothing to update.")
        return pd.DataFrame()

    if failed:
        raise RuntimeError(
            "Incomplete download. Missing tickers: "
            + ", ".join(failed)
        )

    return pd.DataFrame(downloaded)


# --------------------------------------------------
# CALCULATE HISTORICAL METRICS
# --------------------------------------------------

def calculate_metrics(prices):
    prices = prices.sort_values(["Ticker", "Date"]).copy()

    for col in [
        "Open", "High", "Low", "Close",
        "Adj_Close", "Volume"
    ]:
        prices[col] = pd.to_numeric(
            prices[col], errors="coerce"
        )

    prices["Daily_Return"] = (
        prices.groupby("Ticker")["Adj_Close"]
        .pct_change()
    )

    prices["Cumulative_Return"] = (
        prices.groupby("Ticker")["Daily_Return"]
        .transform(lambda x: (1 + x).cumprod() - 1)
    )

    prices["Running_Peak"] = (
        prices.groupby("Ticker")["Adj_Close"].cummax()
    )

    prices["Drawdown"] = (
        prices["Adj_Close"] / prices["Running_Peak"] - 1
    )

    prices["Rolling_Volatility_30D"] = (
        prices.groupby("Ticker")["Daily_Return"]
        .transform(
            lambda x: x.rolling(30, min_periods=30).std()
            * np.sqrt(TRADING_DAYS)
        )
    )

    prices["Rolling_Volatility_90D"] = (
        prices.groupby("Ticker")["Daily_Return"]
        .transform(
            lambda x: x.rolling(90, min_periods=90).std()
            * np.sqrt(TRADING_DAYS)
        )
    )

    return prices[PRICE_COLUMNS]


# --------------------------------------------------
# REBUILD SUMMARY TABLE
# --------------------------------------------------

def build_summary(prices):
    summaries = []

    daily_rf = (
        (1 + RISK_FREE_RATE) ** (1 / TRADING_DAYS) - 1
    )

    for ticker, group in prices.groupby("Ticker"):
        group = group.sort_values("Date").copy()

        returns = group["Daily_Return"].dropna()

        starting_price = group["Adj_Close"].iloc[0]
        latest_price = group["Adj_Close"].iloc[-1]

        daily_volatility = returns.std()
        mean_daily_return = returns.mean()

        trading_days = len(returns)

        calendar_days = (
            pd.Timestamp(group["Date"].max())
            - pd.Timestamp(group["Date"].min())
        ).days

        years = calendar_days / 365.25

        annualised_return = (
            (latest_price / starting_price) ** (1 / years) - 1
            if years > 0 and starting_price > 0
            else np.nan
        )

        annualised_volatility = (
            daily_volatility * np.sqrt(TRADING_DAYS)
        )

        sharpe_ratio = (
            ((mean_daily_return - daily_rf) / daily_volatility)
            * np.sqrt(TRADING_DAYS)
            if daily_volatility and not np.isnan(daily_volatility)
            else np.nan
        )

        summaries.append({
            "Stock": group["Stock"].iloc[-1],
            "Ticker": ticker,
            "Starting_Price": starting_price,
            "Latest_Price": latest_price,
            "Mean_Daily_Return": mean_daily_return,
            "Daily_Volatility": daily_volatility,
            "Total_Return": latest_price / starting_price - 1,
            "Trading_Days": trading_days,
            "Annualised_Return": annualised_return,
            "Annualised_Volatility": annualised_volatility,
            "Maximum_Drawdown": group["Drawdown"].min(),
            "Sharpe_Ratio": sharpe_ratio,
            "Average_30D_Volatility":
                group["Rolling_Volatility_30D"].mean(),
            "Average_90D_Volatility":
                group["Rolling_Volatility_90D"].mean(),
            "Maximum_30D_Volatility":
                group["Rolling_Volatility_30D"].max(),
            "Maximum_90D_Volatility":
                group["Rolling_Volatility_90D"].max(),
            "Latest_30D_Volatility":
                group["Rolling_Volatility_30D"].iloc[-1],
            "Latest_90D_Volatility":
                group["Rolling_Volatility_90D"].iloc[-1],
        })

    return pd.DataFrame(summaries)


# --------------------------------------------------
# MAIN UPDATE PROCESS
# --------------------------------------------------

def main():
    start_time = time.time()

    if not PRICES_FILE.exists() or not SUMMARY_FILE.exists():
        raise FileNotFoundError("Required cloud CSV files not found.")

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    print("Reading existing historical data...")

    existing = pd.read_csv(
        PRICES_FILE,
        parse_dates=["Date"]
    )

    stock_names = (
        existing.drop_duplicates("Ticker")
        .set_index("Ticker")["Stock"]
        .to_dict()
    )

    if not all(ticker in stock_names for ticker in TICKERS):
        raise ValueError("One or more required tickers are missing.")

    existing["Date"] = pd.to_datetime(existing["Date"]).dt.date

    recent = download_recent_data(stock_names)

    if recent.empty:
        return

    recent["Date"] = pd.to_datetime(recent["Date"]).dt.date

    existing_keys = set(
        zip(existing["Ticker"], existing["Date"])
    )

    recent = recent[
        ~recent.apply(
            lambda row: (row["Ticker"], row["Date"]) in existing_keys,
            axis=1
        )
    ].copy()

    if recent.empty:
        print("No new trading dates found. Existing files unchanged.")
        return

    print(f"New records found: {len(recent)}")

    combined = pd.concat(
        [existing, recent],
        ignore_index=True
    )

    combined = combined.drop_duplicates(
        subset=["Ticker", "Date"],
        keep="last"
    )

    print("Recalculating historical metrics...")

    combined = calculate_metrics(combined)

    print("Rebuilding bank summary...")

    summary = build_summary(combined)

    if len(summary) != len(TICKERS):
        raise RuntimeError("Summary validation failed.")

    if combined[["Ticker", "Date"]].duplicated().any():
        raise RuntimeError("Duplicate ticker-date records detected.")

    if combined["Adj_Close"].isna().any():
        raise RuntimeError("Missing adjusted closing prices detected.")

    # Write temporary files first, then replace originals.
    prices_temp = PRICES_FILE.with_suffix(".tmp")
    summary_temp = SUMMARY_FILE.with_suffix(".tmp")

    combined.to_csv(
        prices_temp,
        index=False,
        date_format="%Y-%m-%d",
        float_format="%.10f"
    )

    summary.to_csv(
        summary_temp,
        index=False,
        float_format="%.10f"
    )

    prices_temp.replace(PRICES_FILE)
    summary_temp.replace(SUMMARY_FILE)

    elapsed = time.time() - start_time

    print("\nUPDATE COMPLETED SUCCESSFULLY")
    print(f"Banks processed: {len(TICKERS)}")
    print(f"New records inserted: {len(recent)}")
    print(f"Total price records: {len(combined)}")
    print(f"Latest market date: {combined['Date'].max()}")
    print(f"Execution time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nUPDATE FAILED: {exc}")
        sys.exit(1)
