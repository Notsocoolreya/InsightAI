
import pandas as pd
import numpy as np


# ==========================================
# DATA PREPARATION
# ==========================================

def prepare_data(df):

    data = df.copy()

    for column in ["Order Date", "Ship Date"]:

        if column in data.columns:

            data[column] = pd.to_datetime(
                data[column],
                format="mixed",
                errors="coerce",
                dayfirst=False,
            )

    for column in [
        "Sales", "Profit", "Discount", "Quantity"
    ]:

        if column in data.columns:

            data[column] = pd.to_numeric(
                data[column],
                errors="coerce",
            ).replace(
                [np.inf, -np.inf], np.nan
            )

    return data


# ==========================================
# YEAR-OVER-YEAR GROWTH
# ==========================================

def annual_performance(df):

    data = df.dropna(
        subset=["Order Date"]
    ).copy()

    data["Year"] = data["Order Date"].dt.year

    annual = (
        data.groupby("Year")
        .agg(
            Revenue=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Orders=("Order ID", "nunique"),
        )
        .sort_index()
    )

    if annual.empty:
        return annual.reset_index()

    annual = annual.reindex(
        range(
            int(annual.index.min()),
            int(annual.index.max()) + 1,
        )
    )

    annual.index.name = "Year"

    previous_revenue = annual["Revenue"].shift(1)
    previous_profit = annual["Profit"].shift(1)

    annual["Revenue Growth (%)"] = (
        (annual["Revenue"] - previous_revenue)
        / previous_revenue.where(previous_revenue > 0)
        * 100
    )

    annual["Profit Growth (%)"] = (
        (annual["Profit"] - previous_profit)
        / previous_profit.where(previous_profit > 0)
        * 100
    )

    annual["Profit Margin (%)"] = (
        annual["Profit"]
        / annual["Revenue"].replace(0, np.nan)
        * 100
    )

    return annual.reset_index()


# ==========================================
# RFM CUSTOMER SEGMENTATION
# ==========================================

def calculate_rfm(df):

    data = df.dropna(
        subset=[
            "Customer ID",
            "Order ID",
            "Order Date",
            "Sales",
        ]
    ).copy()

    if data.empty:
        return pd.DataFrame()

    reference_date = (
        data["Order Date"].max()
        + pd.Timedelta(days=1)
    )

    rfm = (
        data.groupby("Customer ID")
        .agg(
            Recency=(
                "Order Date",
                lambda x: (
                    reference_date - x.max()
                ).days
            ),
            Frequency=("Order ID", "nunique"),
            Monetary=("Sales", "sum"),
        )
        .reset_index()
    )

    # Percentile-based scores.
    # Equal values receive equal ranks.

    def score(series, ascending=True):

        ranks = series.rank(
            method="average",
            ascending=ascending,
            pct=True,
        )

        return (
            np.ceil(ranks * 5)
            .clip(1, 5)
            .astype(int)
        )

    rfm["R Score"] = score(
        rfm["Recency"],
        ascending=False,
    )

    rfm["F Score"] = score(
        rfm["Frequency"]
    )

    rfm["M Score"] = score(
        rfm["Monetary"]
    )

    rfm["RFM Score"] = (
        rfm["R Score"]
        + rfm["F Score"]
        + rfm["M Score"]
    )

    conditions = [
        (
            (rfm["R Score"] >= 4)
            & (rfm["F Score"] >= 4)
            & (rfm["M Score"] >= 4)
        ),
        (
            (rfm["R Score"] <= 2)
            & (rfm["F Score"] >= 4)
        ),
        (
            (rfm["R Score"] >= 4)
            & (rfm["F Score"] <= 2)
        ),
        (
            (rfm["F Score"] >= 4)
            & (rfm["R Score"] >= 3)
        ),
        (
            (rfm["R Score"] <= 2)
            & (rfm["F Score"] <= 2)
        ),
        (
            rfm["M Score"] >= 4
        ),
    ]

    labels = [
        "Champions",
        "At Risk",
        "Recent Customers",
        "Loyal Customers",
        "Inactive Customers",
        "High Value",
    ]

    rfm["Customer Group"] = np.select(
        conditions,
        labels,
        default="Potential Loyalists",
    )

    return rfm.sort_values(
        "RFM Score",
        ascending=False,
    )


# ==========================================
# PROFITABILITY ANALYSIS
# ==========================================

def profitability_analysis(df, column):

    result = (
        df.groupby(column, dropna=False)
        .agg(
            Revenue=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Orders=("Order ID", "nunique"),
        )
        .reset_index()
    )

    result["Profit Margin (%)"] = (
        result["Profit"]
        / result["Revenue"].replace(0, np.nan)
        * 100
    )

    result["Status"] = np.select(
        [
            result["Profit"] < 0,
            result["Profit"] == 0,
        ],
        [
            "Loss Making",
            "Break Even",
        ],
        default="Profitable",
    )

    return result.sort_values(
        "Profit",
        ascending=False,
    )


# ==========================================
# DISCOUNT IMPACT ANALYSIS
# ==========================================

def discount_analysis(df):

    data = df[
        df["Discount"].between(0, 1)
    ].copy()

    data["Discount Band"] = pd.cut(
        data["Discount"],
        bins=[
            -0.000001,
            0,
            0.10,
            0.20,
            0.40,
            1.00,
        ],
        labels=[
            "No Discount",
            "1–10%",
            ">10–20%",
            ">20–40%",
            ">40–100%",
        ],
        include_lowest=True,
    )

    result = (
        data.groupby(
            "Discount Band",
            observed=True,
        )
        .agg(
            Revenue=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Transactions=("Sales", "size"),
            Average_Profit=("Profit", "mean"),
        )
        .reset_index()
    )

    result["Profit Margin (%)"] = (
        result["Profit"]
        / result["Revenue"].replace(0, np.nan)
        * 100
    )

    return result


# ==========================================
# SHIPPING PERFORMANCE
# ==========================================

def shipping_analysis(df):

    data = df.copy()

    data["Shipping Days"] = (
        data["Ship Date"]
        - data["Order Date"]
    ).dt.days

    data = data[
        data["Shipping Days"] >= 0
    ].dropna(
        subset=["Order ID", "Ship Mode"]
    )

    # Aggregate to order level within each mode
    # so multi-item orders are not over-weighted.

    orders = (
        data.groupby(
            ["Order ID", "Ship Mode"]
        )
        .agg(
            Shipping_Days=("Shipping Days", "max")
        )
        .reset_index()
    )

    result = (
        orders.groupby("Ship Mode")
        .agg(
            Average_Days=("Shipping_Days", "mean"),
            Median_Days=("Shipping_Days", "median"),
            Maximum_Days=("Shipping_Days", "max"),
            Orders=("Order ID", "nunique"),
        )
        .reset_index()
        .sort_values("Average_Days")
    )

    return result


# ==========================================
# AUTOMATIC BUSINESS INSIGHTS
# ==========================================

def generate_business_insights(df):

    insights = []

    category = profitability_analysis(
        df, "Category"
    )

    products = profitability_analysis(
        df, "Sub-Category"
    )

    states = profitability_analysis(
        df, "State"
    )

    annual = annual_performance(df)
    rfm = calculate_rfm(df)
    discounts = discount_analysis(df)
    shipping = shipping_analysis(df)

    # Strongest revenue category

    if not category.empty:

        best = category.sort_values(
            "Revenue",
            ascending=False,
        ).iloc[0]

        insights.append({
            "Title": "Leading Revenue Category",
            "Finding": (
                f"{best['Category']} generates "
                f"${best['Revenue']:,.2f} in revenue."
            ),
            "Recommendation": (
                "Review inventory availability and "
                "growth opportunities in this category."
            ),
            "Type": "Opportunity",
        })

    # Loss-making products

    losses = products[
        products["Profit"] < 0
    ].sort_values("Profit")

    if not losses.empty:

        worst = losses.iloc[0]

        insights.append({
            "Title": "Product Profitability Risk",
            "Finding": (
                f"{worst['Sub-Category']} records "
                f"a net loss of "
                f"${abs(worst['Profit']):,.2f}."
            ),
            "Recommendation": (
                "Investigate pricing, discounts "
                "and product-level costs."
            ),
            "Type": "Risk",
        })

    # Geographic profitability

    state_losses = states[
        states["Profit"] < 0
    ].sort_values("Profit")

    if not state_losses.empty:

        worst = state_losses.iloc[0]

        insights.append({
            "Title": "Regional Profitability Risk",
            "Finding": (
                f"{worst['State']} records "
                f"a net loss of "
                f"${abs(worst['Profit']):,.2f}."
            ),
            "Recommendation": (
                "Investigate regional product mix, "
                "pricing and operating costs."
            ),
            "Type": "Risk",
        })

    # Annual growth

    if "Revenue Growth (%)" in annual.columns:

        valid_growth = annual.dropna(
            subset=["Revenue Growth (%)"]
        )

        if not valid_growth.empty:

            latest = valid_growth.iloc[-1]

            growth = latest["Revenue Growth (%)"]

            insights.append({
                "Title": "Annual Revenue Growth",
                "Finding": (
                    f"Recorded revenue changed by "
                    f"{growth:+.2f}% in "
                    f"{int(latest['Year'])} "
                    "compared with the previous year."
                ),
                "Recommendation": (
                    "Verify comparable year coverage "
                    "and investigate growth drivers."
                ),
                "Type": (
                    "Opportunity"
                    if growth >= 0
                    else "Risk"
                ),
            })

    # Customer retention

    if not rfm.empty:

        at_risk = rfm[
            rfm["Customer Group"] == "At Risk"
        ]

        if not at_risk.empty:

            insights.append({
                "Title": "Customer Retention",
                "Finding": (
                    f"{len(at_risk)} customers are "
                    "classified as At Risk, with "
                    f"${at_risk['Monetary'].sum():,.2f} "
                    "in historical spending."
                ),
                "Recommendation": (
                    "Consider targeted retention "
                    "campaigns for these customers."
                ),
                "Type": "Risk",
            })

    # Discount impact

    negative_discounts = discounts[
        discounts["Profit"] < 0
    ].sort_values("Profit")

    if not negative_discounts.empty:

        worst = negative_discounts.iloc[0]

        insights.append({
            "Title": "Discount Profitability",
            "Finding": (
                f"The {worst['Discount Band']} "
                "discount band records a net loss of "
                f"${abs(worst['Profit']):,.2f}."
            ),
            "Recommendation": (
                "Review discount policies and test "
                "whether alternative pricing improves "
                "profitability."
            ),
            "Type": "Risk",
        })

    # Shipping efficiency

    if not shipping.empty:

        fastest = shipping.iloc[0]

        insights.append({
            "Title": "Shipping Performance",
            "Finding": (
                f"{fastest['Ship Mode']} has the "
                "shortest observed average shipping "
                f"duration of "
                f"{fastest['Average_Days']:.2f} days."
            ),
            "Recommendation": (
                "Compare shipping speed with cost "
                "and customer satisfaction before "
                "changing shipping policies."
            ),
            "Type": "Information",
        })

    return insights
