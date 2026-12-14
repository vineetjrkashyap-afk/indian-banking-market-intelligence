
from fastapi import FastAPI, HTTPException, Query
from pathlib import Path
from datetime import datetime
import pandas as pd

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

PRICES_FILE = DATA_DIR / "master_prices.csv"
SUMMARY_FILE = DATA_DIR / "master_summary.csv"

app = FastAPI(
    title="Indian Banking Market Intelligence API",
    description="Performance and risk analytics for 12 Indian banking stocks.",
    version="1.0.0"
)

# ==========================================
# LOAD DATASETS
# ==========================================

try:
    master_prices = pd.read_csv(
        PRICES_FILE,
        parse_dates=["Date"]
    )

    master_summary = pd.read_csv(SUMMARY_FILE)

    master_prices = master_prices.sort_values(
        ["Stock", "Date"]
    ).reset_index(drop=True)

    master_summary = master_summary.sort_values(
        "Stock"
    ).reset_index(drop=True)

except Exception as e:
    raise RuntimeError(f"Unable to load datasets: {e}")


# ==========================================
# ROOT ENDPOINT
# ==========================================

@app.get("/")
def root():

    return {
        "project": "Indian Banking Market Intelligence Platform",
        "status": "running",
        "total_stocks": int(master_summary["Stock"].nunique()),
        "total_price_records": len(master_prices),
        "documentation": "/docs"
    }


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "prices_loaded": not master_prices.empty,
        "summary_loaded": not master_summary.empty,
        "total_price_records": len(master_prices),
        "total_stocks": int(master_summary["Stock"].nunique()),
        "last_available_date": str(
            master_prices["Date"].max().date()
        )
    }


# ==========================================
# STOCK LIST
# ==========================================

@app.get("/stocks")
def get_stocks():

    stocks = (
        master_summary[["Stock", "Ticker"]]
        .sort_values("Stock")
        .to_dict(orient="records")
    )

    return {
        "total_stocks": len(stocks),
        "stocks": stocks
    }


# ==========================================
# PERFORMANCE SUMMARY
# ==========================================

@app.get("/summary")
def get_summary():

    summary = master_summary.copy()

    summary = summary.rename(
        columns={
            "Trading_Days": "Return_Observations"
        }
    )

    return {
        "total_stocks": len(summary),
        "metrics": summary.to_dict(orient="records")
    }


# ==========================================
# HISTORICAL PRICE DATA
# ==========================================

@app.get("/prices")
def get_prices(
    ticker: str = None,
    start_date: str = None,
    end_date: str = None,
    limit: int = Query(default=100, ge=1, le=2000),
    offset: int = Query(default=0, ge=0)
):

    filtered = master_prices.copy()

    if ticker:

        ticker = ticker.upper()

        if ticker not in master_prices["Ticker"].unique():
            raise HTTPException(
                status_code=404,
                detail="Ticker not found."
            )

        filtered = filtered[
            filtered["Ticker"] == ticker
        ]

    if start_date:

        try:
            start = datetime.strptime(
                start_date, "%Y-%m-%d"
            ).date()

        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid start_date format. Use YYYY-MM-DD."
            )

        filtered = filtered[
            filtered["Date"].dt.date >= start
        ]

    if end_date:

        try:
            end = datetime.strptime(
                end_date, "%Y-%m-%d"
            ).date()

        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid end_date format. Use YYYY-MM-DD."
            )

        filtered = filtered[
            filtered["Date"].dt.date <= end
        ]

    if start_date and end_date and start > end:
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be later than end_date."
        )

    total_records = len(filtered)

    if total_records == 0:
        raise HTTPException(
            status_code=404,
            detail="No matching price records found."
        )

    page = filtered.iloc[
        offset:offset + limit
    ]

    page = page.astype(object).where(
        pd.notna(page), None
    )

    return {
        "total_records": total_records,
        "limit": limit,
        "offset": offset,
        "returned_records": len(page),
        "prices": page.to_dict(orient="records")
    }


# ==========================================
# INDIVIDUAL STOCK HISTORY
# ==========================================

@app.get("/prices/{ticker}")
def get_stock_prices(ticker: str):

    ticker = ticker.upper()

    stock_data = master_prices[
        master_prices["Ticker"] == ticker
    ]

    if stock_data.empty:
        raise HTTPException(
            status_code=404,
            detail="Ticker not found."
        )

    stock_data = stock_data.astype(object).where(
        pd.notna(stock_data), None
    )

    return {
        "ticker": ticker,
        "stock": stock_data["Stock"].iloc[0],
        "total_records": len(stock_data),
        "prices": stock_data.to_dict(orient="records")
    }
