import hashlib

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules.forecasting import (
    MODEL_NAMES,
    MINIMUM_MONTHS,
    run_forecasting,
    prepare_monthly_sales,
    export_forecast,
)

from modules.chart_theme import style_chart


# ==========================================
# THEME CONFIGURATION
# ==========================================

LAVENDER = "#7C3AED"
LILAC = "#DDD6FE"
PERIWINKLE = "#A5B4FC"
INDIGO = "#4F46E5"
MUTED = "#65558A"


# ==========================================
# CUSTOM STYLING
# ==========================================

def apply_forecasting_styles():

    st.html("""
    <style>
    .st-key-forecast_controls {
        background: linear-gradient(145deg, #F0EAFF, #E5E7FF) !important;
        border: 1px solid #D8CCF4 !important;
        border-radius: 20px;
        padding: 20px;
    }

    .forecast-header {
        padding: 32px;
        margin-bottom: 24px;
        border-radius: 24px;
        border: 1px solid rgba(167,139,250,0.22);
        background:
            radial-gradient(
                circle at top right,
                rgba(167,139,250,0.18),
                transparent 55%
            ),
            linear-gradient(
                135deg,
                #3B1D75,
                #6D28D9,
                #4F46E5
            );
    }

    .forecast-eyebrow {
        color: #DDD6FE;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 2.5px;
        margin-bottom: 12px;
    }

    .forecast-title {
        font-family: "Outfit", sans-serif;
        color: #FFFFFF;
        font-size: clamp(28px, 4vw, 40px);
        font-weight: 750;
        letter-spacing: -1.5px;
        line-height: 1.2;
    }

    .forecast-accent {
        color: #C7D2FE;
    }

    .forecast-description {
        color: #E0E7FF;
        font-size: 14px;
        line-height: 1.8;
        max-width: 720px;
        margin-top: 12px;
    }

    .forecast-section {
        font-family: "Outfit", sans-serif;
        color: #312E81;
        font-size: 20px;
        font-weight: 650;
        margin-top: 24px;
        margin-bottom: 12px;
    }

    .forecast-empty {
        text-align: center;
        padding: 48px 24px;
        background: linear-gradient(145deg, #EDE9FE, #E0E7FF);
        border: 1px dashed rgba(167,139,250,0.3);
        border-radius: 20px;
        margin-top: 20px;
    }

    .forecast-empty-icon {
        font-size: 38px;
        color: #A78BFA;
        margin-bottom: 14px;
    }

    .forecast-empty-title {
        color: #312E81;
        font-size: 22px;
        font-weight: 650;
    }

    .forecast-empty-text {
        color: #65558A;
        font-size: 14px;
        margin-top: 10px;
        line-height: 1.7;
    }

    .forecast-footer {
        text-align: center;
        color: #65558A;
        font-size: 12px;
        padding: 24px 0;
        margin-top: 24px;
        border-top: 1px solid #D8CCF4;
    }

    </style>
    """)


# ==========================================
# MODEL DESCRIPTIONS
# ==========================================

MODEL_DESCRIPTIONS = {

    "Auto":
        "Automatically selects the model with "
        "the lowest validation MAE.",

    "Naive Forecast":
        "Uses the latest observed monthly values "
        "as the prediction for future months.",

    "Seasonal Naive":
        "Predicts values using the corresponding "
        "month from the previous year.",

    "Linear Regression":
        "Learns time trends and seasonal features "
        "using NumPy least squares.",

    "Holt-Winters":
        "Uses additive exponential smoothing "
        "to capture level, trend and seasonality.",

}


# ==========================================
# DATASET IDENTITY
# ==========================================

def get_forecast_dataset_id(df):

    return hashlib.sha256(
        df.to_csv(index=False).encode("utf-8")
    ).hexdigest()


# ==========================================
# NUMBER FORMATTING
# ==========================================

def format_amount(value):

    return f"{value:,.2f}"


# ==========================================
# HISTORICAL AND FUTURE FORECAST CHART
# ==========================================

def create_forecast_chart(result):

    historical = result["historical_sales"]
    forecast = result["forecast"]

    fig = go.Figure()

    fig.add_trace(

        go.Scatter(

            x=historical["Month"],
            y=historical["Sales"],

            mode="lines+markers",

            name="Historical Values",

            line=dict(
                color=LAVENDER,
                width=3
            ),

            marker=dict(size=5),

            hovertemplate=(
                "%{x|%b %Y}<br>"
                "Actual value: %{y:,.2f}"
                "<extra></extra>"
            ),

        )

    )

    # Connect the last historical observation
    # to the future forecast line.

    forecast_dates = [

        historical["Month"].iloc[-1],

        *forecast["Month"].tolist()

    ]

    forecast_values = [

        historical["Sales"].iloc[-1],

        *forecast["Predicted Sales"].tolist()

    ]

    fig.add_trace(

        go.Scatter(

            x=forecast_dates,
            y=forecast_values,

            mode="lines+markers",

            name="Forecast Path",

            line=dict(
                color=INDIGO,
                width=3,
                dash="dash"
            ),

            marker=dict(size=7),

            hovertemplate=(
                "%{x|%b %Y}<br>"
                "Value: %{y:,.2f}"
                "<extra></extra>"
            ),

        )

    )

    forecast_start = forecast["Month"].iloc[0]

    forecast_end = (

        forecast["Month"].iloc[-1]

        + pd.DateOffset(months=1)

    )

    fig.add_vrect(

        x0=forecast_start,
        x1=forecast_end,

        fillcolor="rgba(79,70,229,0.09)",

        line_width=0,

        layer="below",

    )

    fig = style_chart(fig)

    fig.update_layout(

        title="Historical Values & Future Forecast",

        height=460,

        xaxis_title="Month",

        yaxis_title="Value",

        hovermode="x unified",

        legend=dict(
            orientation="h",
            y=1.08,
            x=0
        ),

    )

    fig.update_yaxes(
        tickformat=",.0f"
    )

    return fig


# ==========================================
# MONTHLY FORECAST BAR CHART
# ==========================================

def create_monthly_forecast_chart(result):

    forecast = result["forecast"]

    peak_index = forecast[
        "Predicted Sales"
    ].idxmax()

    colors = [

        "#5B21B6" if index == peak_index
        else "#A78BFA"

        for index in forecast.index

    ]

    fig = go.Figure(

        go.Bar(

            x=forecast["Month"].dt.strftime(
                "%b %Y"
            ),

            y=forecast["Predicted Sales"],

            marker_color=colors,

            text=forecast[
                "Predicted Sales"
            ].map(lambda value: f"{value:,.0f}"),

            textposition="outside",

            hovertemplate=(
                "%{x}<br>"
                "Predicted value: %{y:,.2f}"
                "<extra></extra>"
            ),

        )

    )

    fig = style_chart(fig)

    fig.update_layout(

        title="Monthly Predictions",

        height=400,

        xaxis_title="Forecast Month",

        yaxis_title="Predicted Value",

        showlegend=False,

    )

    fig.update_yaxes(

        rangemode="tozero",

        tickformat=",.0f",

    )

    fig.update_traces(
        cliponaxis=False
    )

    return fig


# ==========================================
# MODEL COMPARISON CHART
# ==========================================

def create_model_comparison_chart(result):

    comparison = result[
        "model_comparison"
    ].sort_values("MAE", ascending=False)

    colors = [

        LAVENDER if model == result["best_model"]
        else PERIWINKLE

        for model in comparison["Model"]

    ]

    fig = go.Figure(

        go.Bar(

            x=comparison["MAE"],

            y=comparison["Model"],

            orientation="h",

            marker_color=colors,

            text=comparison["MAE"].map(
                lambda value: f"{value:,.2f}"
            ),

            textposition="auto",

            hovertemplate=(
                "%{y}<br>"
                "Validation MAE: %{x:,.2f}"
                "<extra></extra>"
            ),

        )

    )

    fig = style_chart(fig)

    fig.update_layout(

        title="Forecasting Model Comparison",

        height=380,

        xaxis_title="Validation MAE",

        yaxis_title=None,

        showlegend=False,

    )

    return fig


# ==========================================
# TEST PERFORMANCE CHART
# ==========================================

def create_test_performance_chart(result):

    test = result["test_predictions"]

    fig = go.Figure()

    fig.add_trace(

        go.Scatter(

            x=test["Month"],

            y=test["Actual Sales"],

            name="Actual Value",

            mode="lines+markers",

            line=dict(
                color=LAVENDER,
                width=3
            ),

            marker=dict(size=8),

        )

    )

    fig.add_trace(

        go.Scatter(

            x=test["Month"],

            y=test["Predicted Sales"],

            name="Predicted Value",

            mode="lines+markers",

            line=dict(
                color=INDIGO,
                width=3,
                dash="dash"
            ),

            marker=dict(size=8),

        )

    )

    fig = style_chart(fig)

    fig.update_layout(

        title="Actual vs Predicted — Unseen Test Data",

        height=420,

        hovermode="x unified",

        xaxis_title="Test Month",

        yaxis_title="Value",

    )

    return fig


# ==========================================
# CHRONOLOGICAL DATA SPLIT CHART
# ==========================================

def create_data_split_chart(result):

    fig = go.Figure()

    sections = [

        (
            "Training",
            result["training_months"],
            LAVENDER
        ),

        (
            "Validation",
            result["validation_months"],
            PERIWINKLE
        ),

        (
            "Testing",
            result["testing_months"],
            INDIGO
        ),

    ]

    for label, months, color in sections:

        fig.add_trace(

            go.Bar(

                x=[months],

                y=["Historical Data"],

                name=label,

                orientation="h",

                marker_color=color,

                text=[f"{label}: {months}m"],

                textposition="inside",

                hovertemplate=(
                    f"{label}: {months} months"
                    "<extra></extra>"
                ),

            )

        )

    fig = style_chart(fig)

    fig.update_layout(

        title="Chronological Dataset Split",

        barmode="stack",

        height=230,

        xaxis_title="Number of Months",

        yaxis_title=None,

        legend=dict(
            orientation="h",
            y=-0.35
        ),

    )

    fig.update_yaxes(
        showticklabels=False
    )

    return fig


# ==========================================
# FORECAST SUMMARY
# ==========================================

def render_forecast_summary(result):

    st.html("""
    <div class="forecast-section">
        Forecast Overview
    </div>
    """)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(

        "Selected Model",

        result["selected_model"]

    )

    col2.metric(

        "Final Month Prediction",

        format_amount(
            result["forecast"]["Predicted Sales"].iloc[-1]
        )

    )

    col3.metric(

        "Average Monthly Prediction",

        format_amount(
            result["average_predicted_sales"]
        )

    )

    col4.metric(

        "Peak Forecast Month",

        result["peak_month"].strftime(
            "%b %Y"
        )

    )

    st.caption(

        f"Forecast horizon: "
        f"{result['forecast_months']} months · "
        f"Peak predicted value: "
        f"{format_amount(result['peak_sales'])}"

    )

    if result["selected_model"] == result["best_model"]:

        st.success(

            f"{result['selected_model']} achieved "
            "the lowest validation MAE among "
            "the evaluated models."

        )

    else:

        st.info(

            f"You selected {result['selected_model']}. "
            f"The lowest-validation-MAE model was "
            f"{result['best_model']}."

        )


# ==========================================
# SALES FORECAST TAB
# ==========================================

def render_sales_forecast_tab(result):

    st.plotly_chart(

        create_forecast_chart(result),

        use_container_width=True

    )

    st.caption(

        "The shaded area represents the forecast "
        "period, not a statistical confidence interval."

    )

    st.plotly_chart(

        create_monthly_forecast_chart(result),

        use_container_width=True

    )

    st.markdown("### Monthly Forecast Details")

    forecast_display = result[
        "forecast"
    ].copy()

    forecast_display["Month"] = (

        forecast_display["Month"]
        .dt.strftime("%B %Y")

    )

    forecast_display["Predicted Sales"] = (

        forecast_display["Predicted Sales"]
        .round(2)

    )

    st.dataframe(

        forecast_display.rename(columns={"Predicted Sales": "Predicted Value"}),

        use_container_width=True,

        hide_index=True,

        column_config={

            "Predicted Value":
                st.column_config.NumberColumn(
                    format="%.2f"
                )

        }

    )

    st.download_button(

        label="Download Forecast",

        data=export_forecast(result),

        file_name="insightai_forecast.csv",

        mime="text/csv",

        use_container_width=True,

        key="download_sales_forecast"

    )


# ==========================================
# MODEL COMPARISON TAB
# ==========================================

def render_model_comparison_tab(result):

    st.markdown("### Forecasting Model Leaderboard")

    st.caption(

        "Models are ranked using validation MAE. "
        "Lower MAE, RMSE and MAPE indicate "
        "smaller prediction errors."

    )

    st.plotly_chart(

        create_model_comparison_chart(result),

        use_container_width=True

    )

    comparison = result[
        "model_comparison"
    ].copy()

    numeric_columns = [
        "MAE",
        "RMSE",
        "MAPE"
    ]

    comparison[numeric_columns] = (

        comparison[numeric_columns].round(2)

    )

    st.dataframe(

        comparison,

        hide_index=True,

        use_container_width=True

    )

    st.markdown("### Evaluation Metrics")

    with st.expander("Understanding MAE"):

        st.write(

            "Mean Absolute Error measures the "
            "average absolute difference between "
            "actual and predicted values."

        )

    with st.expander("Understanding RMSE"):

        st.write(

            "Root Mean Squared Error penalizes "
            "larger prediction errors more strongly."

        )

    with st.expander("Understanding MAPE"):

        st.write(

            "Mean Absolute Percentage Error "
            "expresses prediction errors as an "
            "average percentage of actual values. "
            "Zero actual values are excluded."

        )

    st.download_button(

        "Download Model Comparison",

        comparison.to_csv(index=False),

        file_name="insightai_model_comparison.csv",

        mime="text/csv",

        use_container_width=True,

        key="download_model_comparison"

    )


# ==========================================
# TEST EVALUATION TAB
# ==========================================

def render_test_evaluation_tab(result):

    st.markdown("### Unseen Data Performance")

    st.caption(

        "The selected model is refitted using "
        "training and validation data, then "
        "evaluated on the final unseen test period."

    )

    metrics = result["test_metrics"]

    col1, col2, col3 = st.columns(3)

    col1.metric(

        "Test MAE",

        format_amount(metrics["MAE"])

    )

    col2.metric(

        "Test RMSE",

        format_amount(metrics["RMSE"])

    )

    mape = metrics["MAPE"]

    col3.metric(

        "Test MAPE",

        f"{mape:.2f}%"
        if mape is not None
        else "Unavailable"

    )

    st.caption(

        f"MAPE calculated using "
        f"{metrics['MAPE Observations']} "
        "non-zero actual observations."

    )

    st.plotly_chart(

        create_test_performance_chart(result),

        use_container_width=True

    )

    test_display = result[
        "test_predictions"
    ].copy()

    test_display["Month"] = (

        test_display["Month"]
        .dt.strftime("%B %Y")

    )

    numeric_columns = [

        "Actual Sales",

        "Predicted Sales",

        "Absolute Error"

    ]

    test_display[numeric_columns] = (

        test_display[numeric_columns].round(2)

    )

    st.dataframe(

        test_display.rename(columns={"Actual Sales": "Actual Value", "Predicted Sales": "Predicted Value"}),

        use_container_width=True,

        hide_index=True

    )

    st.download_button(

        "Download Test Evaluation",

        test_display.to_csv(index=False),

        file_name="insightai_test_evaluation.csv",

        mime="text/csv",

        use_container_width=True,

        key="download_test_evaluation"

    )

    st.info(

        "Test metrics describe historical holdout "
        "performance and do not guarantee future "
        "forecast accuracy."

    )


# ==========================================
# METHODOLOGY TAB
# ==========================================

def render_methodology_tab(result):

    st.markdown("### Forecasting Methodology")

    col1, col2, col3 = st.columns(3)

    col1.metric(

        "Training Months",

        result["training_months"]

    )

    col2.metric(

        "Validation Months",

        result["validation_months"]

    )

    col3.metric(

        "Testing Months",

        result["testing_months"]

    )

    st.plotly_chart(

        create_data_split_chart(result),

        use_container_width=True

    )

    st.markdown("### Historical Coverage")

    sections = [

        ("Training", "training_data"),

        ("Validation", "validation_data"),

        ("Testing", "testing_data"),

    ]

    for label, key in sections:

        data = result[key]

        start = data["Month"].iloc[0].strftime(
            "%b %Y"
        )

        end = data["Month"].iloc[-1].strftime(
            "%b %Y"
        )

        st.write(

            f"**{label}:** "
            f"{start} – {end} "
            f"({len(data)} months)"

        )

    st.markdown("### Forecasting Pipeline")

    steps = [

        (
            "01 — Data Preparation",
            "Aggregate valid transaction-level "
            "values using the selected monthly aggregation."
        ),

        (
            "02 — Chronological Splitting",
            "Separate training, validation and "
            "testing periods without shuffling."
        ),

        (
            "03 — Model Evaluation",
            "Compare four forecasting models "
            "using validation error metrics."
        ),

        (
            "04 — Model Selection",
            "Select the lowest validation MAE "
            "model automatically or choose manually."
        ),

        (
            "05 — Holdout Testing",
            "Refit the selected model on training "
            "and validation data, then evaluate "
            "on unseen test data."
        ),

        (
            "06 — Future Prediction",
            "Refit using all historical observations "
            "and forecast future monthly values."
        ),

    ]

    for title, description in steps:

        with st.container(border=True):

            st.markdown(f"**{title}**")

            st.caption(description)

    st.markdown("### Technologies Used")

    st.markdown(

        "**Pandas** · **NumPy** · **SciPy** · "
        "**Plotly** · **Streamlit**"

    )

    st.warning(

        "Forecasts assume that historical patterns "
        "remain relevant. External economic changes, "
        "promotions and unexpected events are not "
        "explicitly modeled. A single historical "
        "holdout provides limited evidence, especially "
        "for longer forecast horizons."

    )


# ==========================================
# MAIN FORECASTING PAGE
# ==========================================

def render_forecasting_page(df):

    apply_forecasting_styles()

    st.html("""
    <div class="forecast-header">

        <div class="forecast-eyebrow">
            PREDICTIVE INTELLIGENCE
        </div>

        <div class="forecast-title">
            Forecasting
            <span class="forecast-accent">
                Studio.
            </span>
        </div>

        <div class="forecast-description">
            Discover what comes next.
            Transform historical observations into
            data-driven predictions using
            statistical forecasting and
            machine learning.
        </div>

    </div>
    """)

    if df.empty:

        st.warning(
            "Connect a dataset to begin forecasting."
        )

        return

    dayfirst = st.checkbox("Interpret ambiguous dates as day/month/year")
    date_options = []
    for c in df.columns:
        series = df[c]
        if pd.api.types.is_datetime64_any_dtype(series):
            date_options.append(c)
        elif not pd.api.types.is_numeric_dtype(series):
            sample = series.dropna().astype(str).head(200)
            if sample.empty:
                continue
            # Require date-like text rather than arbitrary categories or IDs.
            shaped = sample.str.contains(r"\d{4}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|[A-Za-z]{3,}.*\d{4}|\d{4}.*[A-Za-z]{3,}", regex=True)
            parsed = pd.to_datetime(sample.where(shaped), format="mixed", errors="coerce", dayfirst=dayfirst, utc=True)
            if parsed.notna().mean() >= 0.8:
                date_options.append(c)
    target_options = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])]
    if not date_options or not target_options:
        st.info("Forecasting needs a historical date column and a numerical target with at least 36 consecutive months of observations.")
        return
    st.caption("Choose a column containing actual historical dates, not categories or identifiers.")
    date_column = st.selectbox("Date column", date_options, index=date_options.index("Order Date") if "Order Date" in date_options else 0)
    target_column = st.selectbox("Numerical target", target_options, index=target_options.index("Sales") if "Sales" in target_options else 0)
    aggregation = st.selectbox("Monthly aggregation", ["Sum", "Mean", "Median", "Minimum", "Maximum"])
    nonnegative = st.checkbox("Restrict predictions to nonnegative values", value=False)
    st.caption(f"Forecast target: {aggregation} of {target_column} per month.")

    ready = False
    try:
        monthly = prepare_monthly_sales(df, date_column, target_column, aggregation, dayfirst)
        st.success(f"Historical coverage: {len(monthly)} consecutive months · {monthly['Month'].min():%b %Y} to {monthly['Month'].max():%b %Y}")
        ready = True
    except ValueError as error:
        st.info(f"Forecast unavailable: {error}")
        st.session_state.pop("forecast_result", None)

    dataset_id = get_forecast_dataset_id(df)

    if (

        st.session_state.get(
            "forecast_dataset_id"
        ) != dataset_id

    ):

        st.session_state[
            "forecast_dataset_id"
        ] = dataset_id

        st.session_state[
            "forecast_result"
        ] = None

    st.html("""
    <div class="forecast-section">
        Configure Your Forecast
    </div>
    """)

    with st.container(border=True, key="forecast_controls"):

        col1, col2 = st.columns(2)

        with col1:

            forecast_months = st.selectbox(

                "Forecast Horizon",

                options=[3, 6, 12],

                index=1,

                format_func=lambda value:
                    f"{value} Months",

                key="forecast_horizon"

            )

        with col2:

            selected_model = st.selectbox(

                "Forecasting Model",

                options=[
                    "Auto",
                    *MODEL_NAMES
                ],

                key="forecast_model"

            )

        st.caption(

            MODEL_DESCRIPTIONS[
                selected_model
            ]

        )

        st.caption(

            f"Requires at least "
            f"{MINIMUM_MONTHS} consecutive "
            "months of historical observations."

        )

        st.caption(

            "All forecasting calculations run "
            "locally within the application. "
            "No Groq API request is required."

        )

        generate_clicked = st.button(

            "Generate Forecast",

            type="primary",

            use_container_width=True,

            key="generate_sales_forecast", disabled=not ready

        )

    if generate_clicked:

        st.session_state[
            "forecast_result"
        ] = None

        try:

            with st.spinner(

                "Evaluating models and "
                "generating your forecast..."

            ):

                result = run_forecasting(

                    df,

                    forecast_months=forecast_months,

                    selected_model=selected_model, date_column=date_column, target_column=target_column, aggregation=aggregation, dayfirst=dayfirst, nonnegative=nonnegative

                )

                result["requested_model"] = (
                    selected_model
                )

                st.session_state[
                    "forecast_result"
                ] = result

        except Exception as error:

            st.error(

                f"Unable to generate forecast: "
                f"{error}"

            )

    result = st.session_state.get(
        "forecast_result"
    )

    if result is None:

        st.html("""
        <div class="forecast-empty">

            <div class="forecast-empty-icon">
                &#8599;
            </div>

            <div class="forecast-empty-title">
                Your future insights await.
            </div>

            <div class="forecast-empty-text">
                Choose a forecasting model
                and prediction horizon to
                generate your forecast.
            </div>

        </div>
        """)

        return

    if (

        result["forecast_months"]
        != forecast_months

        or result.get("requested_model")
        != selected_model
        or result.get("date_column") != date_column
        or result.get("target_column") != target_column
        or result.get("aggregation") != aggregation
        or result.get("dayfirst") != dayfirst
        or result.get("nonnegative") != nonnegative

    ):

        st.warning(

            "Forecast settings have changed. "
            "Generate a new forecast to apply them. "
            "The results below use your previous settings."

        )

    st.caption(f"Displayed forecast: {result['aggregation']} of {result['target_column']} per month.")
    render_forecast_summary(result)

    tab1, tab2, tab3, tab4 = st.tabs([

        "Forecast",

        "Model Comparison",

        "Test Evaluation",

        "Methodology"

    ])

    with tab1:

        render_sales_forecast_tab(result)

    with tab2:

        render_model_comparison_tab(result)

    with tab3:

        render_test_evaluation_tab(result)

    with tab4:

        render_methodology_tab(result)

    st.html("""
    <div class="forecast-footer">

        INSIGHTAI PREDICTIVE INTELLIGENCE
        &nbsp; &bull; &nbsp;
        Data-driven forecasts, not guarantees.

    </div>
    """)
