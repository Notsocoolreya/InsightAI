
import pandas as pd
import streamlit as st
import plotly.express as px

from modules.chart_theme import COLORS, style_chart

from modules.business_intelligence import (
    prepare_data,
    annual_performance,
    calculate_rfm,
    profitability_analysis,
    discount_analysis,
    shipping_analysis,
    generate_business_insights,
)




# ==========================================
# BUSINESS INTELLIGENCE PAGE
# ==========================================

def render_business_page(df):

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
        <div class="insight-workspace-eyebrow">ADVANCED BUSINESS INTELLIGENCE</div>
        <div class="insight-workspace-title">Business Intelligence Studio</div>
        <div class="insight-workspace-description">Go beyond dashboards. Explore performance, compare meaningful metrics and turn analytical findings into informed decisions.</div>
    </div>
    """)

    required = {
        "Sales",
        "Profit",
        "Order ID",
        "Customer ID",
        "Order Date",
        "Ship Date",
        "Ship Mode",
        "Category",
        "Sub-Category",
        "State",
        "Discount",
    }

    missing = required - set(df.columns)

    if df.empty:
        st.info("Upload a dataset containing records to begin.")
        return

    if missing:
        render_adaptive_business(df)
        return

    data = prepare_data(df)

    if data.empty:

        st.warning("No records available.")
        return

    annual = annual_performance(data)
    rfm = calculate_rfm(data)
    insights = generate_business_insights(data)

    # ======================================
    # TOP METRICS
    # ======================================

    c1, c2, c3 = st.columns(3)

    growth = pd.Series(dtype=float)

    if "Revenue Growth (%)" in annual.columns:

        growth = annual[
            "Revenue Growth (%)"
        ].dropna()

    c1.metric(
        "Latest Annual Revenue Growth",
        (
            f"{growth.iloc[-1]:+.2f}%"
            if not growth.empty
            else "N/A"
        ),
    )

    c2.metric(
        "Customer Groups",
        (
            rfm["Customer Group"].nunique()
            if not rfm.empty
            else 0
        ),
    )

    c3.metric(
        "Business Insights",
        len(insights),
    )

    st.divider()

    tabs = st.tabs([
        "Executive Summary",
        "Growth Analysis",
        "Customer Intelligence",
        "Profitability",
        "Discount Impact",
        "Shipping",
    ])

    # ======================================
    # EXECUTIVE SUMMARY
    # ======================================

    with tabs[0]:

        st.subheader("Beyond the Numbers")

        st.caption(
            "Automatically generated findings "
            "based on actual dataset calculations."
        )

        if not insights:

            st.info(
                "No supported insights are available."
            )

        for item in insights:

            with st.container(border=True):

                icons = {
                    "Opportunity": "✦",
                    "Risk": "⚠",
                    "Information": "◈",
                }

                icon = icons.get(
                    item["Type"], "✦"
                )

                st.markdown(
                    f"#### {icon} {item['Title']}"
                )

                st.write(item["Finding"])

                st.markdown(
                    "**Recommended action**"
                )

                st.write(
                    item["Recommendation"]
                )

                st.caption(
                    item["Type"]
                )

        st.divider()

        report = (
            "# InsightAI — Executive Summary\n\n"
        )

        for item in insights:

            report += (
                f"## {item['Title']}\n\n"
                f"{item['Finding']}\n\n"
                f"Recommendation: "
                f"{item['Recommendation']}\n\n"
            )

        report += (
            "Note: These findings are generated "
            "using predefined analytical rules. "
            "Recommendations require business review."
        )

        st.download_button(
            "Download Executive Summary",
            data=report.encode("utf-8"),
            file_name="insightai_executive_summary.md",
            mime="text/markdown",
            use_container_width=True,
        )

    # ======================================
    # GROWTH ANALYSIS
    # ======================================

    with tabs[1]:

        st.subheader("Annual Business Performance")

        if annual.empty:

            st.info(
                "No valid order dates available."
            )

        else:

            fig = px.bar(
                annual,
                x="Year",
                y=["Revenue", "Profit"],
                barmode="group",
                title="Annual Revenue and Profit",
                color_discrete_sequence=[
                    "#7C3AED",
                    "#4F46E5",
                ],
            )

            fig.update_xaxes(
                type="category"
            )

            st.plotly_chart(
                style_chart(fig),
                    theme=None,
                use_container_width=True,
            )

            fig = px.line(
                annual,
                x="Year",
                y=[
                    "Revenue Growth (%)",
                    "Profit Growth (%)",
                ],
                markers=True,
                title="Year-over-Year Growth",
                color_discrete_sequence=[
                    "#7C3AED",
                    "#4F46E5",
                ],
            )

            fig.update_xaxes(
                type="category"
            )

            st.plotly_chart(
                style_chart(fig),
                    theme=None,
                use_container_width=True,
            )

            st.dataframe(
                annual.round(2),
                hide_index=True,
                use_container_width=True,
            )

            st.caption(
                "Growth is unavailable when the "
                "previous year is missing or its "
                "baseline is non-positive. Partial "
                "years may not be comparable."
            )

    # ======================================
    # CUSTOMER INTELLIGENCE
    # ======================================

    with tabs[2]:

        st.subheader("RFM Customer Segmentation")

        st.caption(
            "Recency · Frequency · Monetary Value"
        )

        if rfm.empty:

            st.info(
                "Insufficient customer transaction data."
            )

        else:

            champions = rfm[
                rfm["Customer Group"] == "Champions"
            ]

            at_risk = rfm[
                rfm["Customer Group"] == "At Risk"
            ]

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Total Customers",
                f"{len(rfm):,}",
            )

            c2.metric(
                "Champions",
                len(champions),
            )

            c3.metric(
                "At Risk",
                len(at_risk),
            )

            segments = (
                rfm.groupby("Customer Group")
                .agg(
                    Customers=("Customer ID", "count"),
                    Revenue=("Monetary", "sum"),
                    Avg_Recency=("Recency", "mean"),
                    Avg_Frequency=("Frequency", "mean"),
                )
                .reset_index()
            )

            group_colors = {
                name: COLORS[i % len(COLORS)]
                for i, name in enumerate(sorted(segments["Customer Group"].unique()))
            }

            left, right = st.columns(2)

            with left:

                fig = px.pie(
                    segments,
                    names="Customer Group",
                    values="Customers",
                    hole=0.65,
                    title="Customer Distribution",
                    color_discrete_map=group_colors,
                )

                st.plotly_chart(
                    style_chart(fig),
                    theme=None,
                    use_container_width=True,
                )

            with right:

                fig = px.bar(
                    segments,
                    x="Revenue",
                    y="Customer Group",
                    orientation="h",
                    color="Customer Group",
                    title="Revenue by Customer Group",
                    color_discrete_map=group_colors,
                )

                fig.update_layout(
                    showlegend=False
                )

                st.plotly_chart(
                    style_chart(fig),
                    theme=None,
                    use_container_width=True,
                )

            fig = px.scatter(
                rfm,
                x="Frequency",
                y="Monetary",
                color="Customer Group",
                hover_data=[
                    "Customer ID",
                    "Recency",
                    "RFM Score",
                ],
                title="Customer Purchasing Behaviour",
                color_discrete_map=group_colors,
            )

            st.plotly_chart(
                style_chart(fig),
                    theme=None,
                use_container_width=True,
            )

            st.subheader("Segment Summary")

            st.dataframe(
                segments.round(2),
                hide_index=True,
                use_container_width=True,
            )

            st.subheader("Explore Customers")

            groups = sorted(
                rfm["Customer Group"].unique()
            )

            selected_group = st.selectbox(
                "Select customer group",
                ["All Customers"] + groups,
            )

            if selected_group == "All Customers":

                filtered = rfm

            else:

                filtered = rfm[
                    rfm["Customer Group"]
                    == selected_group
                ]

            st.dataframe(
                filtered.round(2),
                hide_index=True,
                use_container_width=True,
            )

            st.download_button(
                "Download RFM Analysis",
                data=filtered.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name="insightai_rfm.csv",
                mime="text/csv",
                use_container_width=True,
            )

            st.caption(
                "Recency is measured relative to "
                "one day after the latest order. "
                "Segments use percentile scores "
                "and predefined business rules, "
                "not a trained ML model."
            )

    # ======================================
    # PROFITABILITY
    # ======================================

    with tabs[3]:

        st.subheader("Profitability Intelligence")

        group = st.selectbox(
            "Analyze profitability by",
            [
                "Category",
                "Sub-Category",
                "State",
            ],
        )

        result = profitability_analysis(
            data, group
        )

        losses = result[
            result["Profit"] < 0
        ]

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Profitable Groups",
            int((result["Profit"] > 0).sum()),
        )

        c2.metric(
            "Loss-Making Groups",
            len(losses),
        )

        c3.metric(
            "Combined Net Loss",
            f"{abs(losses['Profit'].sum()):,.2f}",
        )

        fig = px.bar(
            result.sort_values("Profit"),
            x="Profit",
            y=group,
            orientation="h",
            color="Status",
            title=f"Profitability by {group}",
            color_discrete_map={
                "Profitable": "#7C3AED",
                "Loss Making": "#B91C1C",
                "Break Even": "#64748B",
            },
        )

        fig = style_chart(fig)

        fig.update_layout(
            height=max(
                400,
                len(result) * 24
            )
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

        st.dataframe(
            result.round(2),
            hide_index=True,
            use_container_width=True,
        )

        if not losses.empty:

            st.warning(
                "Loss-making groups detected. "
                "Review their pricing, discount "
                "and cost structures."
            )

    # ======================================
    # DISCOUNT IMPACT
    # ======================================

    with tabs[4]:

        st.subheader("Discount Impact Analysis")

        result = discount_analysis(data)

        if result.empty:

            st.info(
                "No valid discount values available."
            )

        else:

            profit_bound = max(float(result["Profit"].abs().max()), 1.0)

            fig = px.bar(
                result,
                x="Discount Band",
                y="Profit",
                color="Profit",
                color_continuous_scale=[
                    "#B91C1C",
                    "#F5F3FF",
                    "#7C3AED",
                ],
                range_color=(-profit_bound, profit_bound),
                title="Profit Across Discount Bands",
            )

            st.plotly_chart(
                style_chart(fig),
                    theme=None,
                use_container_width=True,
            )

            fig = px.line(
                result,
                x="Discount Band",
                y="Profit Margin (%)",
                markers=True,
                title="Discount vs Profit Margin",
                color_discrete_sequence=[
                    "#7C3AED"
                ],
            )

            st.plotly_chart(
                style_chart(fig),
                    theme=None,
                use_container_width=True,
            )

            st.dataframe(
                result.round(2),
                hide_index=True,
                use_container_width=True,
            )

            st.info(
                "Discount and profit relationships "
                "are observational. Product mix "
                "and other factors may influence "
                "the results."
            )

    # ======================================
    # SHIPPING PERFORMANCE
    # ======================================

    with tabs[5]:

        st.subheader("Shipping Performance")

        result = shipping_analysis(data)

        if result.empty:

            st.info(
                "No valid shipping records available."
            )

        else:

            fastest = result.iloc[0]

            c1, c2 = st.columns(2)

            c1.metric(
                "Fastest Shipping Mode",
                fastest["Ship Mode"],
            )

            c2.metric(
                "Average Shipping Duration",
                f"{fastest['Average_Days']:.2f} days",
            )

            fig = px.bar(
                result,
                x="Ship Mode",
                y="Average_Days",
                color="Ship Mode",
                title="Average Shipping Duration",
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

            fig = px.pie(
                result,
                names="Ship Mode",
                values="Orders",
                hole=0.65,
                title="Order-Mode Distribution",
                color_discrete_sequence=COLORS,
            )

            st.plotly_chart(
                style_chart(fig),
                    theme=None,
                use_container_width=True,
            )

            st.dataframe(
                result.round(2),
                hide_index=True,
                use_container_width=True,
            )

            st.caption(
                "Shipping duration measures the "
                "time from order date to ship date, "
                "not actual delivery time. Invalid "
                "date sequences are excluded."
            )

def render_adaptive_business(df):
    import numpy as np
    st.caption('Configure meaningful performance indicators for your uploaded dataset.')
    data = df.copy()
    numeric = list(data.select_dtypes(include='number').columns)
    for col in numeric:
        data[col] = data[col].replace([np.inf, -np.inf], np.nan)
    groups = [c for c in data.columns if 1 <= data[c].nunique(dropna=True) <= 100]
    a,b,c = st.columns(3)
    a.metric('Records', f'{len(data):,}')
    b.metric('Available numerical fields', len(numeric))
    c.metric('Completeness', f'{100*(1-data.isna().sum().sum()/max(data.size,1)):.1f}%')
    if not numeric:
        st.info('Select a categorical field to explore record counts. Numerical performance metrics require numerical columns.')
    with st.expander('Configure your intelligence workspace', expanded=True):
        metric = st.selectbox('Performance metric', [None]+numeric, format_func=lambda x: 'Record count' if x is None else str(x), key='bi_adaptive_metric')
        method = st.selectbox('Aggregation', ['Mean','Sum','Median','Minimum','Maximum'], key='bi_adaptive_agg') if metric is not None else 'Count'
        group = st.selectbox('Compare by', [None]+groups, format_func=lambda x: 'No grouping' if x is None else str(x), key='bi_adaptive_group')
    agg = {'Mean':'mean','Sum':'sum','Median':'median','Minimum':'min','Maximum':'max'}
    def summarize(frame):
        if metric is None: return len(frame)
        s = frame[metric].dropna()
        return float(s.agg(agg[method])) if len(s) else float('nan')
    label = 'Record count' if metric is None else f'{method} of {metric}'
    overall = summarize(data)
    summary = pd.DataFrame(columns=['Group','Value','Records'])
    if group is not None:
        rows = []
        for name, frame in data.groupby(group, dropna=False, observed=True):
            rows.append({'Group':str(name), 'Value':summarize(frame), 'Records':len(frame)})
        summary = pd.DataFrame(rows, columns=['Group','Value','Records']).dropna(subset=['Value']).sort_values('Value', ascending=False)
    findings = [f'{label}: {overall:,.2f}' if np.isfinite(overall) else f'{label}: unavailable.']
    if len(summary):
        top, bottom = summary.iloc[0], summary.iloc[-1]
        findings += [f'Highest observed group: {top.Group} ({top.Value:,.2f}; {top.Records} records).', f'Lowest observed group: {bottom.Group} ({bottom.Value:,.2f}; {bottom.Records} records).']
    tabs = st.tabs(['Executive Summary','Group Performance','Target Analysis','Time Trends'])
    with tabs[0]:
        st.metric(label, f'{overall:,.2f}' if np.isfinite(overall) else 'Unavailable')
        for finding in findings:
            with st.container(border=True): st.write(finding)
        st.caption('Higher values are not necessarily better. Findings describe the uploaded records, not causal relationships.')
        st.download_button('Download Executive Summary', '# InsightAI — Adaptive Intelligence\n\n'+'\n\n'.join(findings)+'\n\nDescriptive findings only.', 'insightai_summary.md', 'text/markdown')
    with tabs[1]:
        if summary.empty: st.info('Choose a grouping field with up to 100 distinct values and a valid metric.')
        else:
            st.plotly_chart(style_chart(px.bar(summary.head(30).sort_values('Value'), x='Value', y='Group', orientation='h', labels={'Value':label}, color_discrete_sequence=COLORS, title='Group comparison (up to 30 groups)')), theme=None, use_container_width=True)
            st.dataframe(summary, hide_index=True, use_container_width=True)
            st.download_button('Download Group Analysis', summary.to_csv(index=False), 'insightai_groups.csv','text/csv')
    with tabs[2]:
        if metric is None: st.info('Choose a numerical metric to evaluate a target.')
        else:
            target = st.number_input('Target for the selected aggregate', value=0.0, key='bi_adaptive_target')
            direction = st.radio('Desired direction', ['At least target','At most target'], horizontal=True)
            if np.isfinite(overall):
                met = overall >= target if direction == 'At least target' else overall <= target
                st.metric('Difference from target', f'{overall-target:+,.2f}')
                (st.success if met else st.warning)('Target met' if met else 'Target not met')
            if not summary.empty:
                result = summary.copy()
                result['Target met'] = result.Value.ge(target) if direction == 'At least target' else result.Value.le(target)
                st.dataframe(result, hide_index=True, use_container_width=True)
    with tabs[3]:
        dates = list(data.select_dtypes(include=['object','string','datetime','category']).columns)
        date = st.selectbox('Date field', [None]+dates, format_func=lambda x:'Select a date column' if x is None else str(x), key='bi_adaptive_date')
        if date is not None:
            dayfirst = st.checkbox('Day before month in dates', key='bi_adaptive_dayfirst')
            parsed = pd.to_datetime(data[date], errors='coerce', format='mixed', dayfirst=dayfirst, utc=True).dt.tz_localize(None)
            valid = data.loc[parsed.notna()].copy()
            freq = st.selectbox('Period', ['Month','Quarter','Year'])
            st.caption(f'{len(valid):,} of {len(data):,} records have parseable dates.')
            if len(valid):
                periods = parsed.loc[parsed.notna()].dt.to_period({'Month':'M','Quarter':'Q','Year':'Y'}[freq])
                trend = pd.DataFrame([{'Period':str(p),'Value':summarize(frame)} for p,frame in valid.groupby(periods, sort=True)]).dropna(subset=['Value'])
                if len(trend):
                    st.plotly_chart(style_chart(px.line(trend,x='Period',y='Value',markers=True,labels={'Value':label},color_discrete_sequence=COLORS)),theme=None,use_container_width=True)
                    st.dataframe(trend,hide_index=True)
                    st.caption('Only observed periods are shown; missing periods are not assumed to be zero.')
                else: st.info('No valid metric values for the selected dates.')
            else: st.info('No parseable dates in this field.')
