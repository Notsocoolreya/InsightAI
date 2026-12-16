
import numpy as np
import pandas as pd

from scipy.optimize import minimize


# ==========================================
# FORECASTING CONFIGURATION
# ==========================================

MODEL_NAMES = [
    "Naive Forecast",
    "Seasonal Naive",
    "Linear Regression",
    "Holt-Winters",
]

MINIMUM_MONTHS = 36

SEASONAL_PERIOD = 12


# ==========================================
# TIME SERIES PREPROCESSING
# ==========================================

def prepare_monthly_sales(df, date_column="Order Date", target_column="Sales", aggregation="Sum", dayfirst=False):
    if date_column == target_column or not {date_column, target_column}.issubset(df.columns):
        raise ValueError("Choose distinct date and numerical target columns.")
    if aggregation not in {"Sum", "Mean", "Median", "Minimum", "Maximum"}:
        raise ValueError("Unsupported aggregation.")
    if pd.api.types.is_numeric_dtype(df[date_column]):
        raise ValueError("Choose a date column containing actual dates, not numeric identifiers.")
    dates = pd.to_datetime(df[date_column], format="mixed", errors="coerce", dayfirst=dayfirst, utc=True).dt.tz_convert(None)
    values = pd.to_numeric(df[target_column], errors="coerce").replace([np.inf, -np.inf], np.nan)
    if dates.isna().any() or values.isna().any() or df.empty:
        raise ValueError("Selected columns contain missing or invalid values. Review Data Quality first.")
    data = pd.DataFrame({"Month": dates.dt.to_period("M").dt.to_timestamp(), "Sales": values})
    method = {"Sum":"sum", "Mean":"mean", "Median":"median", "Minimum":"min", "Maximum":"max"}[aggregation]
    monthly = data.groupby("Month")["Sales"].agg(method).sort_index()
    monthly = monthly.reindex(pd.date_range(monthly.index.min(), monthly.index.max(), freq="MS"))
    if monthly.isna().any():
        raise ValueError(f"Historical data has {monthly.isna().sum()} missing months. Supply consecutive monthly coverage.")
    if len(monthly) < MINIMUM_MONTHS:
        raise ValueError(f"At least {MINIMUM_MONTHS} consecutive months are required; found {len(monthly)}.")
    return monthly.rename_axis("Month").rename("Sales").reset_index()


# ==========================================
# FEATURE ENGINEERING
# ==========================================

def create_time_features(dates, start_date):

    dates = pd.DatetimeIndex(
        pd.to_datetime(dates)
    )

    month_number = (
        (dates.year - start_date.year) * 12
        + dates.month
        - start_date.month
    )

    features = pd.DataFrame({

        "Time_Index": month_number,

        "Month_Sin": np.sin(
            2 * np.pi * (dates.month - 1) / 12
        ),

        "Month_Cos": np.cos(
            2 * np.pi * (dates.month - 1) / 12
        ),

    })

    return features


# ==========================================
# CHRONOLOGICAL DATA SPLITTING
# ==========================================

def split_time_series(monthly):

    total_months = len(monthly)

    if total_months < MINIMUM_MONTHS:

        raise ValueError(
            "Insufficient historical data."
        )

    holdout_size = min(
        6,
        max(3, total_months // 8)
    )

    train_end = (
        total_months - 2 * holdout_size
    )

    validation_end = (
        total_months - holdout_size
    )

    train = monthly.iloc[
        :train_end
    ].copy()

    validation = monthly.iloc[
        train_end:validation_end
    ].copy()

    test = monthly.iloc[
        validation_end:
    ].copy()

    return train, validation, test


# ==========================================
# MODEL 1: NAIVE FORECAST
# ==========================================

def naive_forecast(history, future_dates):

    last_sales = float(
        history["Sales"].iloc[-1]
    )

    return np.repeat(
        last_sales,
        len(future_dates)
    )


# ==========================================
# MODEL 2: SEASONAL NAIVE
# ==========================================

def seasonal_naive_forecast(
    history,
    future_dates
):

    sales_history = {

        pd.Timestamp(row["Month"]):
        float(row["Sales"])

        for _, row in history.iterrows()

    }

    predictions = []

    for date in future_dates:

        date = pd.Timestamp(date)

        previous_year = (
            date - pd.DateOffset(years=1)
        )

        if previous_year not in sales_history:

            raise ValueError(
                "Insufficient seasonal history."
            )

        prediction = sales_history[
            previous_year
        ]

        predictions.append(prediction)

        sales_history[date] = prediction

    return np.array(
        predictions,
        dtype=float
    )


# ==========================================
# MODEL 3: LINEAR REGRESSION
# NUMPY LEAST SQUARES IMPLEMENTATION
# ==========================================

def linear_regression_forecast(
    history,
    future_dates
):

    start_date = pd.Timestamp(
        history["Month"].iloc[0]
    )

    X_train = create_time_features(
        history["Month"],
        start_date
    ).to_numpy(dtype=float)

    y_train = history[
        "Sales"
    ].to_numpy(dtype=float)

    # Add an intercept column.

    X_train = np.column_stack([
        np.ones(len(X_train)),
        X_train
    ])

    # Learn regression coefficients using
    # the least squares method.

    coefficients = np.linalg.lstsq(
        X_train,
        y_train,
        rcond=None
    )[0]

    X_future = create_time_features(
        future_dates,
        start_date
    ).to_numpy(dtype=float)

    X_future = np.column_stack([
        np.ones(len(X_future)),
        X_future
    ])

    predictions = (
        X_future @ coefficients
    )

    return predictions


# ==========================================
# MODEL 4: HOLT-WINTERS
# ADDITIVE EXPONENTIAL SMOOTHING
# ==========================================

def initialize_holt_winters(
    values,
    season_length=12
):

    if len(values) < 2 * season_length:

        raise ValueError(
            "Holt-Winters requires at least "
            "two complete seasonal cycles."
        )

    first_season = values[
        :season_length
    ]

    second_season = values[
        season_length:2 * season_length
    ]

    first_average = np.mean(
        first_season
    )

    second_average = np.mean(
        second_season
    )

    trend = (
        second_average - first_average
    ) / season_length

    # Estimate initial seasonal effects
    # after accounting for the initial trend.

    seasonal = np.array([

        np.mean([
            first_season[i]
            - first_average
            - trend * (
                i - (season_length - 1) / 2
            ),

            second_season[i]
            - second_average
            - trend * (
                i - (season_length - 1) / 2
            )
        ])

        for i in range(season_length)

    ], dtype=float)

    seasonal -= seasonal.mean()

    # Initial level at the end of the
    # second seasonal cycle.

    level = (
        second_average
        + trend * (season_length - 1) / 2
    )

    return level, trend, seasonal


# ==========================================
# HOLT-WINTERS STATE UPDATES
# ==========================================

def fit_holt_winters_states(
    values,
    alpha,
    beta,
    gamma,
    season_length=12
):

    level, trend, seasonal = (
        initialize_holt_winters(
            values,
            season_length
        )
    )

    errors = []

    for i in range(
        2 * season_length,
        len(values)
    ):

        season_index = (
            i % season_length
        )

        old_season = seasonal[
            season_index
        ]

        prediction = (
            level
            + trend
            + old_season
        )

        actual = values[i]

        errors.append(
            actual - prediction
        )

        previous_level = level

        level = (

            alpha * (
                actual - old_season
            )

            + (1 - alpha) * (
                previous_level + trend
            )

        )

        trend = (

            beta * (
                level - previous_level
            )

            + (1 - beta) * trend

        )

        seasonal[season_index] = (

            gamma * (
                actual - level
            )

            + (1 - gamma) * old_season

        )

    return {

        "level": float(level),

        "trend": float(trend),

        "seasonal": seasonal,

        "errors": np.array(
            errors,
            dtype=float
        ),

    }


# ==========================================
# OPTIMIZE SMOOTHING PARAMETERS
# ==========================================

def optimize_holt_winters(
    values,
    season_length=12
):

    # Scale the objective to improve
    # numerical optimization stability.

    scale = max(
        float(np.mean(np.abs(values))),
        1.0
    )

    initial_parameters = np.array([
        0.3,
        0.1,
        0.2
    ])

    # Avoid fitting three smoothing
    # parameters to very few residuals.

    if len(values) < (
        2 * season_length + 6
    ):

        return initial_parameters

    def objective(parameters):

        alpha, beta, gamma = parameters

        states = fit_holt_winters_states(
            values,
            alpha,
            beta,
            gamma,
            season_length
        )

        errors = states["errors"]

        if len(errors) == 0:

            return 0.0

        return float(
            np.mean(
                (errors / scale) ** 2
            )
        )

    result = minimize(

        objective,

        x0=initial_parameters,

        method="L-BFGS-B",

        bounds=[
            (0.001, 0.999),
            (0.001, 0.999),
            (0.001, 0.999),
        ],

        options={
            "maxiter": 300
        }

    )

    if (
        result.success
        and np.all(np.isfinite(result.x))
        and np.isfinite(result.fun)
        and result.fun <= objective(
            initial_parameters
        )
    ):

        return result.x

    # Safe fallback if optimization fails.

    return initial_parameters


# ==========================================
# GENERATE HOLT-WINTERS FORECAST
# ==========================================

def holt_winters_forecast(
    history,
    future_dates
):

    values = history[
        "Sales"
    ].to_numpy(dtype=float)

    season_length = SEASONAL_PERIOD

    alpha, beta, gamma = (
        optimize_holt_winters(
            values,
            season_length
        )
    )

    states = fit_holt_winters_states(

        values,

        alpha,

        beta,

        gamma,

        season_length

    )

    level = states["level"]

    trend = states["trend"]

    seasonal = states["seasonal"]

    predictions = []

    for step in range(
        1,
        len(future_dates) + 1
    ):

        season_index = (
            len(values) + step - 1
        ) % season_length

        prediction = (

            level

            + step * trend

            + seasonal[season_index]

        )

        predictions.append(
            prediction
        )

    return np.array(
        predictions,
        dtype=float
    )


# ==========================================
# UNIFIED PREDICTION FUNCTION
# ==========================================

def predict_sales(
    model_name,
    history,
    future_dates,
    nonnegative=False
):

    if model_name == "Naive Forecast":

        predictions = naive_forecast(
            history,
            future_dates
        )

    elif model_name == "Seasonal Naive":

        predictions = seasonal_naive_forecast(
            history,
            future_dates
        )

    elif model_name == "Linear Regression":

        predictions = linear_regression_forecast(
            history,
            future_dates
        )

    elif model_name == "Holt-Winters":

        predictions = holt_winters_forecast(
            history,
            future_dates
        )

    else:

        raise ValueError(
            f"Unknown model: {model_name}"
        )

    predictions = np.asarray(
        predictions,
        dtype=float
    )

    if not np.all(
        np.isfinite(predictions)
    ):

        raise ValueError(
            "The model generated invalid predictions."
        )

    # Prevent negative sales forecasts.

    if nonnegative:
        predictions = np.maximum(predictions, 0)

    return predictions


# ==========================================
# MODEL EVALUATION METRICS
# ==========================================

def calculate_forecast_metrics(
    actual,
    predicted
):

    actual = np.asarray(
        actual,
        dtype=float
    )

    predicted = np.asarray(
        predicted,
        dtype=float
    )

    errors = actual - predicted

    # Mean Absolute Error

    mae = np.mean(
        np.abs(errors)
    )

    # Root Mean Squared Error

    rmse = np.sqrt(
        np.mean(errors ** 2)
    )

    # Mean Absolute Percentage Error
    # Exclude zero actual sales.

    nonzero_mask = actual != 0

    if nonzero_mask.any():

        mape = np.mean(

            np.abs(

                errors[nonzero_mask]
                / actual[nonzero_mask]

            )

        ) * 100

        mape = float(mape)

    else:

        mape = None

    return {

        "MAE": float(mae),

        "RMSE": float(rmse),

        "MAPE": mape,

        "MAPE Observations": int(
            nonzero_mask.sum()
        ),

    }


# ==========================================
# COMPARE FORECASTING MODELS
# ==========================================

def evaluate_models(
    train,
    validation,
    nonnegative=False
):

    results = []

    for model_name in MODEL_NAMES:

        predictions = predict_sales(

            model_name,

            train,

            validation["Month"], nonnegative=nonnegative

        )

        metrics = calculate_forecast_metrics(

            validation["Sales"],

            predictions

        )

        results.append({

            "Model": model_name,

            "MAE": metrics["MAE"],

            "RMSE": metrics["RMSE"],

            "MAPE": metrics["MAPE"],

            "MAPE Observations":
                metrics["MAPE Observations"],

        })

    comparison = pd.DataFrame(
        results
    )

    comparison = (

        comparison

        .sort_values(
            ["MAE", "RMSE", "Model"]
        )

        .reset_index(drop=True)

    )

    comparison.insert(

        0,

        "Rank",

        range(
            1,
            len(comparison) + 1
        )

    )

    return comparison


# ==========================================
# COMPLETE FORECASTING PIPELINE
# ==========================================

def run_forecasting(

    df,

    forecast_months=6,

    selected_model="Auto",
    *, date_column="Order Date", target_column="Sales", aggregation="Sum", dayfirst=False, nonnegative=False

):

    if forecast_months not in [
        3, 6, 12
    ]:

        raise ValueError(
            "Forecast horizon must be "
            "3, 6 or 12 months."
        )

    if selected_model not in [
        "Auto",
        *MODEL_NAMES
    ]:

        raise ValueError(
            "Invalid forecasting model."
        )

    # Step 1: Prepare monthly sales.

    monthly = prepare_monthly_sales(df, date_column, target_column, aggregation, dayfirst)
    if nonnegative and (monthly["Sales"] < 0).any():
        raise ValueError("Nonnegative forecasting cannot be used with negative historical monthly values.")

    # Step 2: Split chronologically.

    train, validation, test = (
        split_time_series(monthly)
    )

    # Step 3: Compare all models.

    comparison = evaluate_models(
        train,
        validation, nonnegative=nonnegative
    )

    best_model = comparison.iloc[0][
        "Model"
    ]

    # Step 4: Select final model.

    if selected_model == "Auto":

        final_model = best_model

    else:

        final_model = selected_model

    # Step 5: Evaluate on unseen test data.

    development_data = pd.concat(

        [train, validation],

        ignore_index=True

    )

    test_predictions = predict_sales(

        final_model,

        development_data,

        test["Month"], nonnegative=nonnegative

    )

    test_metrics = calculate_forecast_metrics(

        test["Sales"],

        test_predictions

    )

    test_results = pd.DataFrame({

        "Month":
            test["Month"].to_numpy(),

        "Actual Sales":
            test["Sales"].to_numpy(),

        "Predicted Sales":
            test_predictions,

    })

    test_results["Absolute Error"] = (

        test_results["Actual Sales"]

        - test_results["Predicted Sales"]

    ).abs()

    # Step 6: Generate future dates.

    last_month = pd.Timestamp(
        monthly["Month"].iloc[-1]
    )

    future_dates = pd.date_range(

        start=(
            last_month
            + pd.DateOffset(months=1)
        ),

        periods=forecast_months,

        freq="MS"

    )

    # Step 7: Refit on all historical data.

    future_predictions = predict_sales(

        final_model,

        monthly,

        future_dates, nonnegative=nonnegative

    )

    forecast = pd.DataFrame({

        "Month": future_dates,

        "Predicted Sales":
            future_predictions,

    })

    # Step 8: Calculate forecast summaries.

    total_predicted_sales = float(

        forecast["Predicted Sales"].sum()

    )

    average_predicted_sales = float(

        forecast["Predicted Sales"].mean()

    )

    peak_index = forecast[
        "Predicted Sales"
    ].idxmax()

    peak_month = forecast.loc[

        peak_index,

        "Month"

    ]

    peak_sales = float(

        forecast.loc[
            peak_index,
            "Predicted Sales"
        ]

    )

    return {

        "date_column": date_column,
        "target_column": target_column,
        "aggregation": aggregation,
        "dayfirst": dayfirst,
        "nonnegative": nonnegative,
        "historical_sales": monthly,

        "training_data": train,

        "validation_data": validation,

        "testing_data": test,

        "model_comparison": comparison,

        "best_model": best_model,

        "selected_model": final_model,

        "test_metrics": test_metrics,

        "test_predictions": test_results,

        "forecast": forecast,

        "forecast_months": forecast_months,

        "total_predicted_sales":
            total_predicted_sales,

        "average_predicted_sales":
            average_predicted_sales,

        "peak_month": peak_month,

        "peak_sales": peak_sales,

        "training_months": len(train),

        "validation_months": len(validation),

        "testing_months": len(test),

        "historical_months": len(monthly),

    }


# ==========================================
# EXPORT FORECAST RESULTS
# ==========================================

def export_forecast(result):

    forecast = result[
        "forecast"
    ].copy()

    forecast["Month"] = (

        forecast["Month"]

        .dt.strftime("%Y-%m")

    )

    forecast["Predicted Sales"] = (

        forecast["Predicted Sales"]

        .round(2)

    )

    forecast["Model"] = result[
        "selected_model"
    ]

    forecast = forecast.rename(columns={"Predicted Sales": "Predicted Value"})
    forecast["Target"] = result["target_column"]
    forecast["Aggregation"] = result["aggregation"]
    return forecast.to_csv(
        index=False
    )

