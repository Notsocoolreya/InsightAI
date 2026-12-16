import streamlit as st
import plotly.express as px

from modules.analytics import (
    calculate_kpis,
    prepare_business_data,
    grouped_analysis,
    monthly_analysis,
    descriptive_statistics,
    correlation_analysis,
)


# ==========================================
# CHART THEME
# ==========================================

from modules.chart_theme import (
    COLORS, style_chart, CORRELATION_SCALE, SEQUENTIAL_SCALE,
)


# ==========================================
# GENERIC DATASET ANALYSIS
# ==========================================

def render_generic_analytics(df):
    import pandas as pd
    import numpy as np

    data = df.copy()
    numeric = list(data.select_dtypes(include="number").columns)
    numeric = [c for c in numeric if not pd.api.types.is_complex_dtype(data[c])]
    for c in numeric:
        data[c] = data[c].replace([np.inf, -np.inf], np.nan)
    categories = [c for c in data.columns if c not in numeric or data[c].nunique() <= 20]
    st.caption("Adaptive analytics · Explore the columns in your uploaded dataset.")
    with st.expander("Filter your analysis"):
        group = st.selectbox("Filter column", [None] + categories, format_func=lambda x: "No filter" if x is None else str(x), key="adaptive_filter")
        if group is not None:
            values = data[group].dropna().unique().tolist()
            if len(values) <= 200:
                selected = st.multiselect("Include values", values, default=values)
                data = data[data[group].isin(selected)]
            else:
                st.caption("Choose a lower-cardinality column for filtering.")
    if data.empty:
        st.warning("No records match your filters.")
        return
    a,b,c,d = st.columns(4)
    a.metric("Records", f"{len(data):,}")
    b.metric("Columns", len(data.columns))
    c.metric("Numerical fields", len(numeric))
    d.metric("Missing values", f"{data.isna().sum().sum():,}")
    tabs = st.tabs(["Visual Explorer", "Statistical Analysis", "Category Analysis"])
    def show(fig):
        st.plotly_chart(style_chart(fig), theme=None, use_container_width=True)
    with tabs[0]:
        st.subheader("Build your own visualization")
        choices = ["Category counts"]
        if numeric:
            choices += ["Histogram", "Box plot", "Grouped bar", "Line chart", "Scatter plot"]
        kind = st.selectbox("Chart type", choices)
        if kind == "Category counts":
            x = st.selectbox("Column", list(data.columns), key="adaptive_count")
            counts = data[x].astype("string").fillna("(Missing)").value_counts().head(25).rename_axis("Category").reset_index(name="Records")
            show(px.bar(counts, x="Category", y="Records", title=f"Most frequent values: {x}"))
        elif kind in ("Histogram", "Box plot"):
            y = st.selectbox("Numerical field", numeric, key="adaptive_distribution")
            show(px.histogram(data, x=y, nbins=40) if kind == "Histogram" else px.box(data, y=y))
        else:
            left,right = st.columns(2)
            x = left.selectbox("X-axis", numeric if kind == "Scatter plot" else list(data.columns), key="adaptive_x")
            y = right.selectbox("Y-axis", numeric, key="adaptive_y")
            if kind == "Scatter plot":
                sample = data.dropna(subset=list(dict.fromkeys([x,y])))
                if len(sample)>5000:
                    sample=sample.sample(5000, random_state=42)
                    st.caption("Scatter plot uses a reproducible sample of 5,000 records.")
                show(px.scatter(sample, x=x, y=y, opacity=.65))
            else:
                agg = st.selectbox("Aggregation", ["Mean", "Sum", "Median", "Count"])
                if x == y:
                    st.info("Choose different X and Y columns.")
                else:
                    grouped = data.groupby(x, dropna=True, observed=True)[y].agg(agg.lower()).reset_index()
                    if kind == "Grouped bar":
                        grouped=grouped.nlargest(25,y)
                        show(px.bar(grouped,x=x,y=y,title=f"{agg} of {y} by {x} (top 25)"))
                    else:
                        if len(grouped)>1000:
                            st.warning("Too many distinct X values. Select another column or filter the data.")
                        else:
                            show(px.line(grouped.sort_values(x),x=x,y=y,markers=True,title=f"{agg} of {y} by {x}"))
                            st.caption("X values are sorted as stored; date strings may need cleaning before chronological analysis.")
    with tabs[1]:
        st.subheader("Descriptive Statistics")
        if numeric:
            st.dataframe(data[numeric].describe().T.round(2), use_container_width=True)
            if len(numeric)>=2:
                selected=st.multiselect("Correlation fields",numeric,default=numeric[:12],max_selections=20)
                if len(selected)>=2:
                    show(px.imshow(data[selected].corr(),text_auto=".2f",zmin=-1,zmax=1,color_continuous_scale=CORRELATION_SCALE,title="Correlation Matrix"))
                st.caption("Correlation measures association, not causation.")
        else:
            st.info("No numerical fields detected. Category analysis is still available.")
    with tabs[2]:
        field=st.selectbox("Explore column", list(data.columns), key="adaptive_category")
        counts=data[field].astype("string").fillna("(Missing)").value_counts().head(25).rename_axis("Value").reset_index(name="Records")
        counts["Share (%)"]=(counts["Records"]/len(data)*100).round(2)
        show(px.bar(counts,x="Value",y="Records",title="Top 25 values by frequency"))
        st.dataframe(counts,hide_index=True,use_container_width=True)
    st.download_button("Download filtered dataset",data.to_csv(index=False).encode("utf-8"),file_name="insightai_filtered.csv",mime="text/csv")


# ==========================================
# ANALYTICS PAGE
# ==========================================

import json
import math
import re
from urllib.request import urlopen
from urllib.parse import urlencode


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_exchange_rate(source, target):
    # Frankfurter reference rates; not intraday trading quotes.
    url = "https://api.frankfurter.dev/v1/latest?" + urlencode(
        {"base": source, "symbols": target}
    )
    with urlopen(url, timeout=8) as response:
        payload = json.load(response)
    rate = float(payload["rates"][target])
    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("Invalid exchange rate")
    return rate, payload["date"]


def currency_controls(is_sample):
    with st.expander("Currency settings", expanded=True):
        a, b = st.columns(2)
        source = a.text_input(
            "Dataset currency (ISO code)",
            value="USD" if is_sample else "",
            placeholder="e.g. USD, INR, EUR",
            key="analytics_currency_source",
        ).strip().upper()
        target = b.text_input(
            "Display currency (ISO code)",
            value="USD" if is_sample else "",
            placeholder="e.g. INR, GBP, JPY",
            key="analytics_currency_target",
        ).strip().upper()
        if not source or not target:
            st.info("Enter the original and display currency codes to enable conversion. Until then, values are shown in original dataset units.")
            return "", 1.0
        if not all(re.fullmatch(r"[A-Z]{3}", code) for code in (source, target)):
            st.error("Enter three-letter currency codes, such as USD or INR.")
            return None, None
        if source == target:
            return target, 1.0
        mode = st.radio("Exchange rate source", ["Latest reference rate", "Manual rate"], horizontal=True, key="analytics_fx_mode")
        if mode == "Latest reference rate":
            try:
                rate, date = fetch_exchange_rate(source, target)
                st.caption(f"1 {source} = {rate:,.6g} {target} · Frankfurter reference rate dated {date} · Cached for up to one hour.")
            except Exception:
                st.warning("Reference rate unavailable for this pair. Choose Manual rate to continue.")
                return None, None
        else:
            rate = st.number_input(f"Units of {target} per 1 {source}", min_value=0.0, value=0.0, format="%.8f", key=f"analytics_fx_manual_{source}_{target}")
            if not math.isfinite(rate) or rate <= 0:
                st.info("Enter a positive exchange rate.")
                return None, None
            st.caption("User-provided exchange rate; not independently verified.")
        st.caption("One rate is applied to all selected historical transactions for display. This is not historical FX accounting. Other workspaces and the original dataset are unchanged.")
        return target, rate


def format_money(value, currency):
    if value is None or not math.isfinite(float(value)):
        return "Unavailable"
    return f"{currency} {value:,.2f}".strip()


def render_analytics_page(df, is_sample=False):

    st.html("""
    <style>
    .insight-workspace-header {
        background: linear-gradient(
            115deg,
            #3B1D75,
            #6D28D9,
            #4F46E5
        );

        border: 1px solid #A78BFA;
        border-radius: 24px;

        padding: 28px 32px;
        margin-bottom: 20px;

        box-shadow:
            0 12px 32px rgba(76,29,149,0.15);
    }

    .insight-workspace-eyebrow {
        color: #DDD6FE;
        font-size: 10px;
        font-weight: 750;
        letter-spacing: 2px;
        margin-bottom: 10px;
    }

    .insight-workspace-title {
        font-family: "Outfit", sans-serif;
        color: #FFFFFF;
        font-size: clamp(28px, 4vw, 38px);
        font-weight: 750;
        letter-spacing: -1px;
        margin-bottom: 8px;
    }

    .insight-workspace-description {
        color: #E0E7FF;
        font-size: 14px;
        line-height: 1.8;
    }

    </style>
    <div class="insight-workspace-header">
        <div class="insight-workspace-eyebrow">ADAPTIVE ANALYTICS</div>
        <div class="insight-workspace-title">Analytics Studio</div>
        <div class="insight-workspace-description">Discover the story behind your numbers. Explore patterns, uncover relationships and transform raw data into meaningful insights.</div>
    </div>
    """)

    required_columns = {
        "Sales",
        "Profit",
        "Order ID",
        "Customer ID",
        "Order Date",
        "Category",
        "Region",
        "Segment",
        "Sub-Category",
    }

    if df.empty or not len(df.columns):
        st.info("Upload a dataset containing records and columns.")
        return

    if not required_columns.issubset(df.columns):

        render_generic_analytics(df)
        return

    data = prepare_business_data(df)

    # ======================================
    # INTERACTIVE FILTERS
    # ======================================

    with st.expander(
        "✦ Filter your analysis",
        expanded=True,
    ):

        c1, c2, c3 = st.columns(3)

        categories = sorted(
            data["Category"].dropna().unique()
        )

        regions = sorted(
            data["Region"].dropna().unique()
        )

        segments = sorted(
            data["Segment"].dropna().unique()
        )

        selected_categories = c1.multiselect(
            "Category",
            categories,
            default=categories,
        )

        selected_regions = c2.multiselect(
            "Region",
            regions,
            default=regions,
        )

        selected_segments = c3.multiselect(
            "Customer Segment",
            segments,
            default=segments,
        )

        filtered = data[
            data["Category"].isin(
                selected_categories
            )
            & data["Region"].isin(
                selected_regions
            )
            & data["Segment"].isin(
                selected_segments
            )
        ].copy()

        valid_dates = data["Order Date"].dropna()

        if not valid_dates.empty:

            start = valid_dates.min().date()
            end = valid_dates.max().date()

            date_range = st.date_input(
                "Order date range",
                value=(start, end),
                min_value=start,
                max_value=end,
            )

            if len(date_range) == 2:

                dates = filtered["Order Date"].dt.date

                filtered = filtered[
                    (dates >= date_range[0])
                    & (dates <= date_range[1])
                ]

    if filtered.empty:

        st.warning(
            "No records match the selected filters."
        )

        return

    st.caption(
        f"Analyzing {len(filtered):,} "
        f"of {len(data):,} records."
    )

    # ======================================
    # KPI CARDS
    # ======================================

    currency, rate = currency_controls(is_sample)
    if rate is None:
        return
    original_filtered = filtered.copy()
    filtered = filtered.copy()
    for column in ("Sales", "Profit"):
        filtered[column] = filtered[column] * rate
    unit = currency or "original units"
    money_labels = {"Sales": f"Sales ({unit})", "Profit": f"Profit ({unit})"}
    st.caption(f"Monetary values displayed in {unit}. Counts and percentages are unchanged.")
    kpis = calculate_kpis(filtered)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total Revenue",
        format_money(kpis["total_sales"], currency),
    )

    c2.metric(
        "Total Profit",
        format_money(kpis["total_profit"], currency),
    )

    c3.metric(
        "Profit Margin",
        f"{kpis['profit_margin']:.2f}%",
    )

    c4, c5, c6 = st.columns(3)

    c4.metric(
        "Total Orders",
        f"{kpis['total_orders']:,}",
    )

    c5.metric(
        "Total Customers",
        f"{kpis['total_customers']:,}",
    )

    c6.metric(
        "Average Order Value",
        format_money(kpis["average_order_value"], currency),
    )

    st.divider()

    # ======================================
    # ANALYTICS TABS
    # ======================================

    tab1, tab2, tab3 = st.tabs([
        "Sales Performance",
        "Customer & Product Analysis",
        "Statistical Analysis",
    ])

    # ======================================
    # SALES PERFORMANCE
    # ======================================

    with tab1:

        monthly = monthly_analysis(filtered)

        if not monthly.empty:

            fig = px.area(
                monthly,
                x="Month",
                y="Sales",
                title="Monthly Revenue Trend",
                labels=money_labels,
                color_discrete_sequence=[
                    "#7C3AED"
                ],
            )

            fig.update_traces(
                line=dict(
                    width=3,
                    color="#7C3AED",
                ),
                fillcolor="rgba(124,58,237,0.14)",
            )

            st.plotly_chart(
                style_chart(fig),
                theme=None,
                use_container_width=True,
            )

        left, right = st.columns(2)

        category = grouped_analysis(
            filtered,
            "Category",
        )

        with left:

            fig = px.bar(
                category,
                x="Category",
                y="Sales",
                color="Category",
                title="Revenue by Category",
                labels=money_labels,
                color_discrete_sequence=COLORS,
            )

            fig.update_layout(
                showlegend=False
            )

            st.plotly_chart(
                style_chart(fig),
                theme=None,
                use_container_width=True,
            )

        with right:

            fig = px.bar(
                category,
                x="Category",
                y="Profit",
                color="Category",
                title="Profit by Category",
                labels=money_labels,
                color_discrete_sequence=COLORS,
            )

            for trace in fig.data:
                if len(trace.y) and trace.y[0] < 0:
                    trace.marker.color = "#B91C1C"

            fig.update_layout(
                showlegend=False
            )

            st.plotly_chart(
                style_chart(fig),
                theme=None,
                use_container_width=True,
            )

        region = grouped_analysis(
            filtered,
            "Region",
        )

        fig = px.bar(
            region,
            x="Region",
            y=["Sales", "Profit"],
            barmode="group",
            title=f"Regional Performance ({unit})",
            labels=money_labels,
            color_discrete_sequence=[
                "#7C3AED",
                "#4F46E5",
            ],
        )

        st.plotly_chart(
            style_chart(fig),
            theme=None,
            use_container_width=True,
        )

        st.subheader(
            "Category Performance Summary"
        )

        st.dataframe(
            category.rename(columns=money_labels).round(2),
            hide_index=True,
            use_container_width=True,
        )

    # ======================================
    # CUSTOMER & PRODUCT ANALYSIS
    # ======================================

    with tab2:

        segment = grouped_analysis(
            filtered,
            "Segment",
        )

        left, right = st.columns(2)

        with left:

            if (segment["Sales"] >= 0).all() and segment["Sales"].sum() > 0:

                fig = px.pie(
                    segment,
                    names="Segment",
                    values="Sales",
                    hole=0.65,
                    title=f"Revenue by Customer Segment ({unit})",
                    labels=money_labels,
                    color_discrete_sequence=COLORS,
                )

            else:

                fig = px.bar(
                    segment,
                    x="Segment",
                    y="Sales",
                    title=f"Revenue by Customer Segment ({unit})",
                    labels=money_labels,
                    color_discrete_sequence=COLORS,
                )

            st.plotly_chart(
                style_chart(fig),
                theme=None,
                use_container_width=True,
            )

        with right:

            fig = px.bar(
                segment,
                x="Segment",
                y="Profit",
                color="Segment",
                title="Profit by Customer Segment",
                labels=money_labels,
                color_discrete_sequence=COLORS,
            )

            for trace in fig.data:
                if len(trace.y) and trace.y[0] < 0:
                    trace.marker.color = "#B91C1C"

            fig.update_layout(
                showlegend=False
            )

            st.plotly_chart(
                style_chart(fig),
                theme=None,
                use_container_width=True,
            )

        products = grouped_analysis(
            filtered,
            "Sub-Category",
        )

        top_products = products.head(10)

        fig = px.bar(
            top_products.sort_values("Sales"),
            x="Sales",
            y="Sub-Category",
            orientation="h",
            color="Sales",
            color_continuous_scale=SEQUENTIAL_SCALE,
            title="Top 10 Sub-Categories by Revenue",
        )

        st.plotly_chart(
            style_chart(fig),
            theme=None,
            use_container_width=True,
        )

        st.subheader(
            "Product Performance Summary"
        )

        st.dataframe(
            products.rename(columns=money_labels).round(2),
            hide_index=True,
            use_container_width=True,
        )

    # ======================================
    # STATISTICAL ANALYSIS
    # ======================================

    with tab3:

        st.subheader(
            "Descriptive Statistics"
        )

        st.dataframe(
            descriptive_statistics(filtered).replace({"Column": money_labels}),
            hide_index=True,
            use_container_width=True,
        )

        correlation = correlation_analysis(
            filtered
        )

        if len(correlation.columns) >= 2:

            fig = px.imshow(
                correlation,
                text_auto=True,
                zmin=-1,
                zmax=1,
                color_continuous_scale=CORRELATION_SCALE,
                title="Correlation Heatmap",
            )

            st.plotly_chart(
                style_chart(fig),
                theme=None,
                use_container_width=True,
            )

        st.caption(
            "Correlation measures association, "
            "not causation."
        )

        numeric_columns = [
            column
            for column in [
                "Sales",
                "Profit",
                "Quantity",
                "Discount",
            ]
            if column in filtered.columns
        ]

        selected_column = st.selectbox(
            "Explore numerical distribution",
            numeric_columns,
        )

        fig = px.histogram(
            filtered,
            x=selected_column,
            nbins=40,
            title=f"{selected_column} Distribution",
            labels=money_labels,
            color_discrete_sequence=[
                "#7C3AED"
            ],
        )

        st.plotly_chart(
            style_chart(fig),
            theme=None,
            use_container_width=True,
        )

        if "Discount" in filtered.columns:

            fig = px.scatter(
                filtered,
                x="Discount",
                y="Profit",
                color="Category",
                opacity=0.65,
                title="Discount vs Profit",
                labels=money_labels,
                color_discrete_sequence=COLORS,
            )

            st.plotly_chart(
                style_chart(fig),
                theme=None,
                use_container_width=True,
            )

    # ======================================
    # EXPORT
    # ======================================

    st.divider()

    st.download_button(
        "Download Filtered Dataset (original currency)",
        data=original_filtered.to_csv(
            index=False
        ).encode("utf-8"),
        file_name="insightai_analytics.csv",
        mime="text/csv",
        use_container_width=True,
    )

    if currency:
        converted_export = filtered.rename(columns=money_labels)
        st.download_button(
            f"Download Converted Dataset ({currency})",
            data=converted_export.to_csv(index=False).encode("utf-8"),
            file_name=f"insightai_analytics_{currency}.csv",
            mime="text/csv",
            key="download_converted_analytics",
            use_container_width=True,
        )
