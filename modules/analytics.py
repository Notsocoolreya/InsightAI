
import pandas as pd
import numpy as np


# ==========================================
# BUSINESS KPI CALCULATIONS
# ==========================================

def calculate_kpis(df):

    sales = pd.to_numeric(
        df["Sales"], errors="coerce"
    )

    profit = pd.to_numeric(
        df["Profit"], errors="coerce"
    )

    total_sales = sales.sum(min_count=1)
    total_profit = profit.sum(min_count=1)

    total_orders = df["Order ID"].nunique()

    total_customers = df["Customer ID"].nunique()

    profit_margin = (
        total_profit / total_sales * 100
        if total_sales != 0
        else np.nan
    )

    average_order_value = (
        total_sales / total_orders
        if total_orders > 0
        else np.nan
    )

    return {
        "total_sales": total_sales,
        "total_profit": total_profit,
        "total_orders": total_orders,
        "total_customers": total_customers,
        "profit_margin": profit_margin,
        "average_order_value": average_order_value,
    }


# ==========================================
# DATA PREPARATION
# ==========================================

def prepare_business_data(df):

    data = df.copy()

    for column in [
        "Sales",
        "Profit",
        "Quantity",
        "Discount",
    ]:

        if column in data.columns:

            data[column] = pd.to_numeric(
                data[column],
                errors="coerce",
            )

    if "Order Date" in data.columns:

        data["Order Date"] = pd.to_datetime(
            data["Order Date"],
            format="mixed",
            errors="coerce",
            dayfirst=False,
        )

    return data


# ==========================================
# GROUPED BUSINESS ANALYSIS
# ==========================================

def grouped_analysis(df, group_column):

    result = (
        df.groupby(
            group_column,
            dropna=False,
        )
        .agg(
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Orders=("Order ID", "nunique"),
        )
        .reset_index()
    )

    result["Profit Margin"] = (
        result["Profit"]
        .div(result["Sales"].replace(0, np.nan))
        * 100
    )

    return result.sort_values(
        "Sales",
        ascending=False,
    )


# ==========================================
# MONTHLY SALES TRENDS
# ==========================================

def monthly_analysis(df):

    data = df.dropna(
        subset=["Order Date"]
    ).copy()

    data["Month"] = (
        data["Order Date"]
        .dt.to_period("M")
        .dt.to_timestamp()
    )

    monthly = (
        data.groupby("Month")
        .agg(
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Orders=("Order ID", "nunique"),
        )
        .reset_index()
        .sort_values("Month")
    )

    return monthly


# ==========================================
# DESCRIPTIVE STATISTICS
# ==========================================

def descriptive_statistics(df):

    excluded = [
        "Row ID",
        "Postal Code",
        "Order ID",
        "Customer ID",
        "Product ID",
    ]

    numeric = (
        df.select_dtypes(include="number")
        .drop(columns=excluded, errors="ignore")
    )

    if numeric.empty:
        return pd.DataFrame()

    return (
        numeric.describe()
        .T
        .round(2)
        .reset_index()
        .rename(columns={"index": "Column"})
    )


# ==========================================
# CORRELATION ANALYSIS
# ==========================================

def correlation_analysis(df):

    excluded = [
        "Row ID",
        "Postal Code",
        "Order ID",
        "Customer ID",
        "Product ID",
    ]

    numeric = (
        df.select_dtypes(include="number")
        .drop(columns=excluded, errors="ignore")
    )

    return numeric.corr().round(2)
