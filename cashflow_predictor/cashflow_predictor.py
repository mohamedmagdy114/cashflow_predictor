import pandas as pd
from prophet import Prophet
from sklearn.metrics import mean_absolute_error
import frappe


@frappe.whitelist()
def generate_cashflow_forecast():

    
    # 1. Fetch Data from ERPNext
    

    # Get received customer payments (actual cash inflow)
    payment_entries = frappe.get_all(
        "Payment Entry",
        fields=["posting_date", "paid_amount"],
        filters={
            "docstatus": 1,
            "payment_type": "Receive"
        }
    )

    # Get unpaid and partially paid sales invoices
    # These invoices represent expected future cash inflows
    sales_invoices = frappe.get_all(
        "Sales Invoice",
        fields=["due_date", "outstanding_amount"],
        filters={
            "docstatus": 1,
            "status": ["in", ["Unpaid", "Partially Paid"]],
            "outstanding_amount": [">", 0]
        }
    )

    # Convert ERPNext records to DataFrames
    df_payments = pd.DataFrame(payment_entries)
    df_invoices = pd.DataFrame(sales_invoices)

    # Stop execution if there is not enough historical data
    if df_payments.empty or df_invoices.empty:
        frappe.throw("Not enough historical data to generate forecast.")

    
    # 2. Data Preparation
    

    # Convert date columns to datetime format
    df_payments["posting_date"] = pd.to_datetime(df_payments["posting_date"])
    df_invoices["due_date"] = pd.to_datetime(df_invoices["due_date"])

    # Aggregate received payments by week
    history_weekly = (
        df_payments
        .resample("W-SUN", on="posting_date")["paid_amount"]
        .sum()
        .reset_index()
    )
    history_weekly.columns = ["ds", "y"]

    # Aggregate outstanding invoices by week
    regressor_weekly = (
        df_invoices
        .resample("W-SUN", on="due_date")["outstanding_amount"]
        .sum()
        .reset_index()
    )
    regressor_weekly.columns = ["ds", "outstanding_sales"]

    # Merge target and regressor datasets
    dataset = pd.merge(
        history_weekly,
        regressor_weekly,
        on="ds",
        how="outer"
    ).sort_values("ds")

    # Create a continuous weekly timeline
    all_weeks = pd.date_range(
        start=dataset["ds"].min(),
        end=dataset["ds"].max(),
        freq="W-SUN"
    )

    dataset = (
        dataset
        .set_index("ds")
        .reindex(all_weeks)
        .reset_index()
        .rename(columns={"index": "ds"})
    )

    # Fill missing values
    dataset["y"] = dataset["y"].fillna(0)
    dataset["outstanding_sales"] = dataset["outstanding_sales"].ffill().fillna(0)

    
    # 3. Model Validation
    

    train_size = int(len(dataset) * 0.8)
    train_set = dataset.iloc[:train_size]
    test_set = dataset.iloc[train_size:]

    if len(test_set) > 0:
        validation_model = Prophet(
            yearly_seasonality=False,
            weekly_seasonality=False,
            daily_seasonality=False,
            changepoint_prior_scale=0.1
        )

        # Monthly seasonality for weekly data
        validation_model.add_seasonality(
            name="monthly_wave",
            period=4.34,
            fourier_order=3
        )

        validation_model.add_regressor("outstanding_sales")
        validation_model.fit(train_set)

        validation_forecast = validation_model.predict(test_set[["ds", "outstanding_sales"]])

        mae = mean_absolute_error(test_set["y"], validation_forecast["yhat"])

        # Log model performance
        frappe.logger().info(f"Cash Flow Forecast MAE: {mae:.2f}")

    
    # 4. Train Final Model
    

    model = Prophet(
        yearly_seasonality=False,
        weekly_seasonality=False,
        daily_seasonality=False,
        changepoint_prior_scale=0.1,
        seasonality_mode="additive"
    )

    model.add_seasonality(
        name="monthly_wave",
        period=4.34,
        fourier_order=3,
        prior_scale=10.0
    )

    model.add_regressor("outstanding_sales", prior_scale=10.0)
    model.fit(dataset)

    
    # 5. Forecast Next 4 Weeks
    

    future = model.make_future_dataframe(periods=4, freq="W-SUN")

    # Estimate future outstanding invoices using the latest rolling average
    if len(regressor_weekly) >= 2:
        future_outstanding_sales = regressor_weekly["outstanding_sales"].rolling(2).mean().iloc[-1]
    elif len(regressor_weekly) == 1:
        future_outstanding_sales = regressor_weekly["outstanding_sales"].iloc[-1]
    else:
        future_outstanding_sales = 0

    future["outstanding_sales"] = future_outstanding_sales
    forecast = model.predict(future)

    # Prevent negative predictions
    forecast["yhat"] = forecast["yhat"].clip(lower=0)
    forecast["yhat_lower"] = forecast["yhat_lower"].clip(lower=0)

    
    # 6. Prepare Final Output
    

    forecast_report = forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].tail(4)
    return forecast_report.to_dict(orient="records")
