# Indian Banking Market Intelligence Platform

An interactive platform analysing the historical performance, volatility and risk characteristics of 12 Indian banking stocks.

## Project Overview

- 12 Indian banking stocks
- Approximately 5 years of historical data
- 14,832 daily price records
- Data snapshot: 14 December 2026

## Dashboard Features

1. Market Overview
2. Performance Comparison
3. Risk Analytics
4. Correlation Analysis
5. Stock Explorer

## Analytical Metrics

- Daily and cumulative returns
- Annualised returns and volatility
- 30-day and 90-day rolling volatility
- Maximum drawdown
- Sharpe ratio
- Pairwise return correlation

Note: Sharpe ratio uses an assumed annual risk-free rate of 6%.

## Technology Stack

Python, Pandas, NumPy, Plotly, Streamlit, FastAPI, Uvicorn and CSV.

## Project Structure

```text
banking_project/
├── app.py
├── api.py
├── requirements.txt
├── README.md
├── Indian_Banking_Stock_Analytics.ipynb
└── data/
    ├── master_prices.csv
    └── master_summary.csv
```

## Running Locally

Install dependencies:
pip install -r requirements.txt

Start the API:
uvicorn api:app --host 127.0.0.1 --port 8001

Start the dashboard:
streamlit run app.py

Dashboard: http://localhost:8501
API documentation: http://localhost:8001/docs

## Data Limitations

The deployed dashboard uses an exported historical dataset. Automatic daily market-data updates are not currently implemented.

This project is for educational and analytical demonstration purposes and is not investment advice.
