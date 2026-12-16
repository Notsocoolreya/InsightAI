import streamlit as st
import plotly.graph_objects as go

from modules.chart_theme import style_chart, COLORS

from modules.data_cleaning import (
    get_dataset_summary,
    get_column_summary,
    calculate_quality_score,
    validate_data,
    clean_data,
    detect_outliers,
)


def render_quality_page(df):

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
        <div class="insight-workspace-eyebrow">DATA PREPROCESSING</div>
        <div class="insight-workspace-title">Data Health Studio</div>
        <div class="insight-workspace-description">Inspect, refine and prepare your data. Identify quality issues and build a reliable foundation for intelligent analytics.</div>
    </div>
    """)

    st.html("""<style>
    [data-testid="stProgress"] [role="progressbar"] > div {
        background: linear-gradient(90deg, #7C3AED, #4F46E5);
    }
    </style>""")

    summary = get_dataset_summary(df)
    scores = calculate_quality_score(df)

    # QUALITY SCORE

    left, right = st.columns([1, 2])

    with left:

        fig = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=scores["overall"],
                number={
                    "suffix": "%",
                    "font": {
                        "color": "#312E81",
                        "size": 40,
                    },
                },
                title={
                    "text": "Data Quality Score",
                    "font": {
                        "color": "#65558A",
                        "size": 16,
                    },
                },
                gauge={
                    "axis": {
                        "range": [0, 100],
                        "tickcolor": "#65558A",
                    },
                    "bar": {"color": COLORS[0]},
                    "bgcolor": "#DDD6FE",
                    "borderwidth": 0,
                },
            )
        )

        style_chart(fig)
        fig.update_layout(
            height=260,
            margin=dict(l=25, r=25, t=60, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#312E81"),
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

    with right:

        st.subheader("Quality Breakdown")

        for label, key in [
            ("Completeness", "completeness"),
            ("Uniqueness", "uniqueness"),
            ("Validity", "validity"),
        ]:

            score = scores[key]

            if score is None:
                st.caption(
                    f"{label}: Not assessed"
                )
            else:
                st.write(f"{label} — {score}%")

                st.progress(
                    float(score) / 100
                )

        st.caption(
            "Score is based on completeness, exact-row "
            "uniqueness and supported validation checks."
        )

    st.divider()

    # SUMMARY METRICS

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Records", f"{summary['rows']:,}")
    c2.metric("Columns", summary["columns"])
    c3.metric("Missing Values", summary["missing_values"])
    c4.metric("Duplicate Rows", summary["duplicates"])

    # DATA QUALITY TABS

    tab1, tab2, tab3, tab4 = st.tabs([
        "Data Profiling",
        "Smart Cleaning",
        "Validation",
        "Outlier Detection",
    ])

    # TAB 1

    with tab1:

        st.subheader("Column-Level Profiling")

        st.dataframe(
            get_column_summary(df),
            use_container_width=True,
            hide_index=True,
        )

        st.caption(
            "Explore data types, unique values and "
            "missing values across every column."
        )

    # TAB 2

    with tab2:

        st.subheader("Smart Cleaning Controls")

        st.caption(
            "Choose how you want to preprocess your dataset."
        )

        c1, c2 = st.columns(2)

        with c1:

            remove_duplicates = st.checkbox(
                "Remove exact duplicate rows",
                value=True,
            )

            trim_whitespace = st.checkbox(
                "Trim extra whitespace",
                value=True,
            )

        with c2:

            standardize_dates = st.checkbox(
                "Standardize selected date columns",
                value=True,
            )

            convert_numeric = st.checkbox(
                "Convert selected numerical columns",
                value=True,
            )

        date_columns = st.multiselect("Date columns", list(df.columns), disabled=not standardize_dates)
        dayfirst = st.checkbox("Day-first dates (DD/MM/YYYY)", value=False, disabled=not standardize_dates)
        numeric_columns = st.multiselect("Numerical columns to convert", [c for c in df.columns if c not in date_columns], disabled=not convert_numeric)
        st.caption("Only selected columns are converted. Invalid values become missing; dates with time zones are normalized to UTC. Review identifiers and ambiguous dates before converting.")

        missing_strategy = st.selectbox(
            "Missing value treatment",
            [
                "Keep missing values",
                "Drop rows with missing values",
                "Fill numeric values with median",
            ],
        )

        st.caption(
            "Median filling is optional. Avoid imputing "
            "measurements without justification."
        )

        if st.button(
            "✦ Clean My Dataset",
            type="primary",
            use_container_width=True,
        ):

            with st.spinner("Processing your dataset..."):

                cleaned, report = clean_data(
                    df,
                    remove_duplicates=remove_duplicates,
                    trim_whitespace=trim_whitespace,
                    standardize_dates=standardize_dates,
                    convert_numeric=convert_numeric,
                    missing_strategy=missing_strategy,
                    date_columns=date_columns,
                    numeric_columns=numeric_columns,
                    dayfirst=dayfirst,
                )

                st.session_state["cleaned_df"] = cleaned
                st.session_state["cleaning_report"] = report

            st.success("Dataset processed successfully!")

        if "cleaned_df" in st.session_state:

            cleaned = st.session_state["cleaned_df"]

            report = st.session_state["cleaning_report"]

            after = get_dataset_summary(cleaned)

            st.divider()

            st.subheader("Before vs After Cleaning")

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Records Retained",
                f"{after['rows']:,}",
                delta=after["rows"] - summary["rows"],
                delta_color="off",
            )

            c2.metric(
                "Missing Values",
                after["missing_values"],
                delta=(
                    after["missing_values"]
                    - summary["missing_values"]
                ),
                delta_color="inverse",
            )

            c3.metric(
                "Duplicate Rows",
                after["duplicates"],
                delta=(
                    after["duplicates"]
                    - summary["duplicates"]
                ),
                delta_color="inverse",
            )

            st.subheader("Cleaning Activity Report")

            st.dataframe(
                report,
                use_container_width=True,
                hide_index=True,
            )

            st.subheader("Cleaned Dataset Preview")

            st.dataframe(
                cleaned.head(10),
                use_container_width=True,
                hide_index=True,
            )

            st.download_button(
                label="Download Cleaned Dataset",
                data=cleaned.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name="insightai_cleaned_data.csv",
                mime="text/csv",
                use_container_width=True,
            )

            if st.button("Reset Cleaning Results"):

                st.session_state.pop(
                    "cleaned_df", None
                )

                st.session_state.pop(
                    "cleaning_report", None
                )

                st.rerun()

    # TAB 3

    with tab3:

        st.subheader("Dataset Validation")

        validation = validate_data(df, date_columns if standardize_dates else (), numeric_columns if convert_numeric else (), dayfirst)

        if validation.empty:

            st.info(
                "No supported data types "
                "were found for validation."
            )

        else:

            st.dataframe(
                validation,
                use_container_width=True,
                hide_index=True,
            )

            invalid_count = int(
                validation["Invalid Values"].sum()
            )

            if invalid_count == 0:

                st.success(
                    "No violations found in the "
                    "supported validation checks."
                )

            else:

                st.warning(
                    f"{invalid_count} validation "
                    "violations detected."
                )

        st.caption(
            "Negative numerical values are preserved "
            "because their meaning depends on the dataset. The quality score above uses general checks only."
        )

    # TAB 4

    with tab4:

        st.subheader("Statistical Outlier Detection")

        st.caption(
            "Identify unusual numerical observations "
            "using the Interquartile Range method."
        )

        outliers = detect_outliers(df)

        if outliers.empty:

            st.info(
                "No suitable numerical columns "
                "available for IQR analysis."
            )

        else:

            st.dataframe(
                outliers,
                use_container_width=True,
                hide_index=True,
            )

            fig = go.Figure(
                go.Bar(
                    x=outliers["Column"],
                    y=outliers["Outlier Count"],
                    marker_color=COLORS[0],
                    text=outliers["Outlier Count"],
                    textposition="auto",
                )
            )

            style_chart(fig)
            fig.update_layout(
                title="Outliers by Column",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#312E81"),
                xaxis=dict(
                    showgrid=False
                ),
                yaxis=dict(
                    gridcolor="#DDD6FE"
                ),
                height=380,
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )

        st.info(
            "Outliers are flagged for investigation. "
            "No observations are automatically deleted."
        )
