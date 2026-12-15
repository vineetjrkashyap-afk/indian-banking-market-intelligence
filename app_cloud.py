
import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
from pathlib import Path

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Indian Banking Market Intelligence",
    page_icon="📊",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "cloud"

PRICES_FILE = DATA_DIR / "master_prices.csv"
SUMMARY_FILE = DATA_DIR / "master_summary.csv"

st.title("Indian Banking Market Intelligence Platform")
st.caption(
    "Performance, risk and correlation analysis "
    "of 12 Indian banking stocks"
)

# ==========================================
# LOAD DATA
# ==========================================

@st.cache_data(ttl=300)
def load_data():

    summary = pd.read_csv(SUMMARY_FILE)

    prices = pd.read_csv(
        PRICES_FILE,
        parse_dates=["Date"]
    )

    prices = prices.sort_values(
        ["Ticker", "Date"]
    )

    return summary, prices


try:

    dashboard_summary, price_data = load_data()

    if dashboard_summary.empty or price_data.empty:
        st.error("The banking datasets are empty.")
        st.stop()

    latest_date = price_data["Date"].max()

except Exception as e:

    st.error(f"Unable to load banking data: {e}")
    st.stop()


# ==========================================
# GLOBAL FORMATTING
# ==========================================

def format_percentage(value):

    return f"{value * 100:.2f}%"


def format_number(value):

    return f"{value:,.2f}"


def executive_takeaway(text):

    st.subheader("Executive Takeaway")
    st.markdown(text)


st.sidebar.title("Navigation")

st.sidebar.radio(
    "Select Dashboard Section",
    [
        "Market Overview",
        "Performance Comparison",
        "Risk Analytics",
        "Correlation Analysis",
        "Stock Explorer"
    ],
    key="section"
)

section = st.session_state.section

st.sidebar.divider()

st.sidebar.caption(
    f"Latest market data: {latest_date.strftime('%d %b %Y')}"
)

st.sidebar.caption("Data source: Yahoo Finance")

# ==========================================
# SECTION 1: MARKET OVERVIEW
# ==========================================

if section == "Market Overview":

    st.header("Market Overview")

    st.write(
        "A snapshot of the performance of the "
        "Indian banking stocks covered in this analysis."
    )

    highest_return = dashboard_summary.loc[
        dashboard_summary["Annualised_Return"].idxmax()
    ]

    highest_sharpe = dashboard_summary.loc[
        dashboard_summary["Sharpe_Ratio"].idxmax()
    ]

    lowest_drawdown = dashboard_summary.loc[
        dashboard_summary["Maximum_Drawdown"].idxmax()
    ]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Stocks Tracked",
        len(dashboard_summary)
    )

    col2.metric(
        "Highest Annualised Return",
        highest_return["Stock"],
        format_percentage(highest_return["Annualised_Return"])
    )

    col3.metric(
        "Highest Sharpe Ratio",
        highest_sharpe["Stock"],
        f"{highest_sharpe['Sharpe_Ratio']:.2f}"
    )

    col4.metric(
        "Lowest Drawdown",
        lowest_drawdown["Stock"],
        format_percentage(lowest_drawdown["Maximum_Drawdown"])
    )

    st.divider()

    st.subheader("Annualised Return by Bank")

    return_data = dashboard_summary.sort_values(
        "Annualised_Return"
    )

    fig = px.bar(
        return_data,
        x="Annualised_Return",
        y="Stock",
        orientation="h",
        color="Annualised_Return",
        color_continuous_scale="Teal",
        text=return_data["Annualised_Return"].apply(
            lambda x: f"{x:.1%}"
        ),
        title="Annualised Returns Across Banking Stocks"
    )

    fig.update_layout(
        template="plotly_dark",
        height=550,
        xaxis_title="Annualised Return",
        yaxis_title="Bank",
        coloraxis_showscale=False
    )

    fig.update_traces(textposition="outside")

    st.plotly_chart(fig, width="stretch")

    executive_takeaway(
        f"""
        - **{highest_return['Stock']}** delivered the highest
          annualised return of
          **{format_percentage(highest_return['Annualised_Return'])}**.
        - **{highest_sharpe['Stock']}** recorded the highest
          Sharpe Ratio of **{highest_sharpe['Sharpe_Ratio']:.2f}**.
        - **{lowest_drawdown['Stock']}** experienced the
          least severe maximum drawdown at
          **{format_percentage(lowest_drawdown['Maximum_Drawdown'])}**.
        """
    )


# ==========================================
# SECTION 2: PERFORMANCE COMPARISON
# ==========================================

elif section == "Performance Comparison":

    st.header("Performance Comparison")

    st.write(
        "Compare historical performance using different metrics."
    )

    metric_options = {
        "Total Return": "Total_Return",
        "Annualised Return": "Annualised_Return",
        "Annualised Volatility": "Annualised_Volatility",
        "Sharpe Ratio": "Sharpe_Ratio"
    }

    selected_metric = st.selectbox(
        "Select Performance Metric",
        list(metric_options.keys())
    )

    metric_column = metric_options[selected_metric]

    comparison_data = dashboard_summary.sort_values(
        metric_column
    )

    fig = px.bar(
        comparison_data,
        x=metric_column,
        y="Stock",
        orientation="h",
        color=metric_column,
        color_continuous_scale="Teal",
        title=f"{selected_metric} Comparison"
    )

    fig.update_layout(
        template="plotly_dark",
        height=550,
        xaxis_title=selected_metric,
        yaxis_title="Bank",
        coloraxis_showscale=False
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Performance Ranking")

    ranking_data = dashboard_summary[
        ["Stock", "Ticker", metric_column]
    ].sort_values(
        metric_column,
        ascending=False
    ).reset_index(drop=True)

    ranking_data.index += 1

    st.dataframe(
        ranking_data,
        width="stretch"
    )

    best_performer = dashboard_summary.loc[
        dashboard_summary[metric_column].idxmax()
    ]

    if selected_metric == "Sharpe Ratio":

        executive_takeaway(
            f"""
            - **{best_performer['Stock']}** recorded the highest
              Sharpe Ratio at **{best_performer[metric_column]:.2f}**.
            - Rankings vary by metric, highlighting the importance
              of evaluating both returns and risk.
            """
        )

    else:

        executive_takeaway(
            f"""
            - **{best_performer['Stock']}** recorded the highest
              {selected_metric} at
              **{format_percentage(best_performer[metric_column])}**.
            - Rankings vary by metric, highlighting the importance
              of evaluating both returns and risk.
            """
        )


# ==========================================
# SECTION 3: RISK ANALYTICS
# ==========================================

elif section == "Risk Analytics":

    st.header("Risk Analytics")

    st.write(
        "Evaluate the relationship between returns, "
        "volatility and downside risk."
    )

    highest_volatility = dashboard_summary.loc[
        dashboard_summary["Annualised_Volatility"].idxmax()
    ]

    deepest_drawdown = dashboard_summary.loc[
        dashboard_summary["Maximum_Drawdown"].idxmin()
    ]

    highest_sharpe = dashboard_summary.loc[
        dashboard_summary["Sharpe_Ratio"].idxmax()
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Highest Volatility",
        highest_volatility["Stock"],
        format_percentage(highest_volatility["Annualised_Volatility"])
    )

    col2.metric(
        "Deepest Maximum Drawdown",
        deepest_drawdown["Stock"],
        format_percentage(deepest_drawdown["Maximum_Drawdown"])
    )

    col3.metric(
        "Highest Sharpe Ratio",
        highest_sharpe["Stock"],
        f"{highest_sharpe['Sharpe_Ratio']:.2f}"
    )

    st.divider()

    # RISK VS RETURN

    st.subheader("Risk vs Return Analysis")

    average_return = dashboard_summary[
        "Annualised_Return"
    ].mean()

    average_volatility = dashboard_summary[
        "Annualised_Volatility"
    ].mean()

    fig = px.scatter(
        dashboard_summary,
        x="Annualised_Volatility",
        y="Annualised_Return",
        color="Sharpe_Ratio",
        size=dashboard_summary["Total_Return"].abs() + 0.05,
        text="Stock",
        color_continuous_scale="RdYlGn",
        hover_data={
            "Annualised_Volatility": ":.2%",
            "Annualised_Return": ":.2%",
            "Sharpe_Ratio": ":.2f",
            "Maximum_Drawdown": ":.2%"
        },
        title="Risk-Return Profile of Banking Stocks"
    )

    fig.add_vline(
        x=average_volatility,
        line_dash="dash"
    )

    fig.add_hline(
        y=average_return,
        line_dash="dash"
    )

    fig.update_traces(textposition="top center")

    fig.update_layout(
        template="plotly_dark",
        height=650,
        xaxis_title="Annualised Volatility",
        yaxis_title="Annualised Return"
    )

    st.plotly_chart(fig, width="stretch")

    st.caption(
        "Bubble size represents absolute total return. "
        "Colour represents Sharpe Ratio. "
        "Dashed lines represent sample averages."
    )

    # MAXIMUM DRAWDOWN

    st.subheader("Maximum Drawdown Comparison")

    drawdown_data = dashboard_summary.sort_values(
        "Maximum_Drawdown"
    )

    fig = px.bar(
        drawdown_data,
        x="Maximum_Drawdown",
        y="Stock",
        orientation="h",
        color="Maximum_Drawdown",
        color_continuous_scale="RdYlGn",
        title="Maximum Drawdown Across Banking Stocks"
    )

    fig.update_layout(
        template="plotly_dark",
        height=500,
        xaxis_title="Maximum Drawdown",
        yaxis_title="Bank",
        coloraxis_showscale=False
    )

    st.plotly_chart(fig, width="stretch")

    # ANNUALISED VOLATILITY

    st.subheader("Annualised Volatility Comparison")

    volatility_data = dashboard_summary.sort_values(
        "Annualised_Volatility",
        ascending=False
    )

    fig = px.bar(
        volatility_data,
        x="Stock",
        y="Annualised_Volatility",
        color="Annualised_Volatility",
        color_continuous_scale="OrRd",
        title="Annualised Volatility Across Banking Stocks"
    )

    fig.update_layout(
        template="plotly_dark",
        height=450,
        xaxis_title="Bank",
        yaxis_title="Annualised Volatility",
        coloraxis_showscale=False
    )

    st.plotly_chart(fig, width="stretch")

    executive_takeaway(
        f"""
        - **{highest_volatility['Stock']}** recorded the highest
          annualised volatility at
          **{format_percentage(highest_volatility['Annualised_Volatility'])}**.
        - **{deepest_drawdown['Stock']}** experienced the deepest
          maximum drawdown at
          **{format_percentage(deepest_drawdown['Maximum_Drawdown'])}**.
        - **{highest_sharpe['Stock']}** generated the highest
          risk-adjusted return, with a Sharpe Ratio of
          **{highest_sharpe['Sharpe_Ratio']:.2f}**.
        """
    )


# ==========================================
# SECTION 4: CORRELATION ANALYSIS
# ==========================================

elif section == "Correlation Analysis":

    st.header("Correlation Analysis")

    st.write(
        "Examine the relationship between daily returns "
        "across the 12 Indian banking stocks."
    )

    returns = price_data.pivot(
        index="Date",
        columns="Stock",
        values="Daily_Return"
    )

    corr_matrix = returns.corr()

    st.subheader("Banking Stock Correlation Heatmap")

    fig = px.imshow(
        corr_matrix,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        aspect="auto",
        labels={
            "x": "Bank",
            "y": "Bank",
            "color": "Correlation"
        },
        title="Daily Return Correlation Across 12 Banks"
    )

    fig.update_layout(
        template="plotly_dark",
        height=750,
        xaxis_side="bottom"
    )

    st.plotly_chart(fig, width="stretch")

    # UNIQUE BANK PAIRS

    pairs = (
        corr_matrix
        .rename_axis(
            index="Bank 1",
            columns="Bank 2"
        )
        .stack()
        .rename("Correlation")
        .reset_index()
    )

    pairs = pairs[
        pairs["Bank 1"] < pairs["Bank 2"]
    ].dropna()

    strongest_pair = pairs.loc[
        pairs["Correlation"].idxmax()
    ]

    weakest_pair = pairs.loc[
        pairs["Correlation"].idxmin()
    ]

    col1, col2 = st.columns(2)

    col1.metric(
        "Strongest Correlation",
        f"{strongest_pair['Correlation']:.2f}",
        f"{strongest_pair['Bank 1']} - {strongest_pair['Bank 2']}"
    )

    col2.metric(
        "Weakest Correlation",
        f"{weakest_pair['Correlation']:.2f}",
        f"{weakest_pair['Bank 1']} - {weakest_pair['Bank 2']}"
    )

    st.subheader("Bank Pair Correlations")

    pair_table = pairs.sort_values(
        "Correlation",
        ascending=False
    ).reset_index(drop=True)

    st.dataframe(
        pair_table.style.format({
            "Correlation": "{:.3f}"
        }),
        width="stretch"
    )

    executive_takeaway(
        f"""
        - **{strongest_pair['Bank 1']} and
          {strongest_pair['Bank 2']}** recorded the strongest
          return correlation at **{strongest_pair['Correlation']:.2f}**.
        - **{weakest_pair['Bank 1']} and
          {weakest_pair['Bank 2']}** recorded the weakest
          return correlation at **{weakest_pair['Correlation']:.2f}**.
        - Higher correlation indicates stronger historical
          co-movement between bank returns.
        - Correlation measures historical association and does
          not guarantee future diversification benefits.
        """
    )


# ==========================================
# SECTION 5: STOCK EXPLORER
# ==========================================

elif section == "Stock Explorer":

    st.header("Individual Stock Explorer")

    st.write(
        "Explore historical prices, returns, drawdowns "
        "and rolling volatility for an individual bank."
    )

    stock_options = dashboard_summary[
        ["Stock", "Ticker"]
    ].sort_values("Stock")

    selected_stock = st.selectbox(
        "Select Banking Stock",
        stock_options["Stock"].tolist()
    )

    selected_ticker = stock_options.loc[
        stock_options["Stock"] == selected_stock,
        "Ticker"
    ].iloc[0]

    stock_data = price_data[
        price_data["Ticker"] == selected_ticker
    ].copy()

    stock_data = stock_data.sort_values("Date")

    stock_metrics = dashboard_summary.loc[
        dashboard_summary["Ticker"] == selected_ticker
    ].iloc[0]

    if stock_data.empty:
        st.error("No historical data available for this bank.")
        st.stop()

    # KPI CARDS

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Latest Adjusted Price",
        f"₹{stock_data['Adj_Close'].iloc[-1]:,.2f}"
    )

    col2.metric(
        "Total Return",
        format_percentage(stock_metrics["Total_Return"])
    )

    col3.metric(
        "Annualised Return",
        format_percentage(stock_metrics["Annualised_Return"])
    )

    col4, col5, col6 = st.columns(3)

    col4.metric(
        "Annualised Volatility",
        format_percentage(stock_metrics["Annualised_Volatility"])
    )

    col5.metric(
        "Sharpe Ratio",
        f"{stock_metrics['Sharpe_Ratio']:.2f}"
    )

    col6.metric(
        "Maximum Drawdown",
        format_percentage(stock_metrics["Maximum_Drawdown"])
    )

    st.divider()

    # HISTORICAL PRICE

    st.subheader("Historical Adjusted Price")

    fig = px.line(
        stock_data,
        x="Date",
        y="Adj_Close",
        title=f"{selected_stock} - Historical Adjusted Price"
    )

    fig.update_traces(line=dict(width=2))

    fig.update_layout(
        template="plotly_dark",
        height=450,
        xaxis_title="Date",
        yaxis_title="Adjusted Price (₹)"
    )

    st.plotly_chart(fig, width="stretch")

    # DRAWDOWN

    st.subheader("Historical Drawdown")

    fig = px.area(
        stock_data,
        x="Date",
        y="Drawdown",
        title=f"{selected_stock} - Historical Drawdown"
    )

    fig.update_layout(
        template="plotly_dark",
        height=400,
        xaxis_title="Date",
        yaxis_title="Drawdown"
    )

    st.plotly_chart(fig, width="stretch")

    # ROLLING VOLATILITY

    st.subheader("Rolling Volatility Analysis")

    volatility_columns = [
        "Rolling_Volatility_30D",
        "Rolling_Volatility_90D"
    ]

    volatility_data = stock_data[
        ["Date"] + volatility_columns
    ].melt(
        id_vars="Date",
        var_name="Volatility Period",
        value_name="Annualised Volatility"
    )

    volatility_data["Volatility Period"] = (
        volatility_data["Volatility Period"]
        .replace({
            "Rolling_Volatility_30D": "30-Day",
            "Rolling_Volatility_90D": "90-Day"
        })
    )

    fig = px.line(
        volatility_data,
        x="Date",
        y="Annualised Volatility",
        color="Volatility Period",
        title=f"{selected_stock} - Rolling Annualised Volatility"
    )

    fig.update_layout(
        template="plotly_dark",
        height=450,
        xaxis_title="Date",
        yaxis_title="Annualised Volatility"
    )

    st.plotly_chart(fig, width="stretch")

    # RECENT TRADING RECORDS

    st.subheader("Recent Trading Records")

    recent_data = stock_data.tail(10).sort_values(
        "Date",
        ascending=False
    )

    st.dataframe(
        recent_data[
            [
                "Date",
                "Open",
                "High",
                "Low",
                "Close",
                "Adj_Close",
                "Volume",
                "Daily_Return"
            ]
        ],
        width="stretch"
    )
