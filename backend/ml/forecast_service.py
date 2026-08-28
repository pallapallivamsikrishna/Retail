import os
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd
from sqlalchemy.orm import Session

from app.models.inventory import Inventory
from app.models.product import Product
from digital_twin.forecast import forecast_daily_demand

from .train_model import FEATURES, MODEL_PATH


def ml_forecast(db: Session, product_id: int, horizon_days: int) -> dict:
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return {"product_id": product_id, "error": "Product not found"}

    if not MODEL_PATH.exists():
        return {
            "product_id": product_id,
            "error": "ML model is not trained. Run python -m ml.train_model first.",
        }

    bundle = joblib.load(MODEL_PATH)
    model = bundle["model"]
    history = forecast_daily_demand(db, product_id, horizon_days)
    inventory = db.query(Inventory).filter(Inventory.product_id == product_id).first()
    stock = inventory.quantity if inventory else 0
    baseline_weekly = max(history["forecast_daily_demand"] * 7, 1)

    dataset_store = int(os.getenv("WALMART_STORE", "1"))
    dataset_department = int(os.getenv("WALMART_DEPARTMENT", "1"))
    current = pd.DataFrame([{
        "store": dataset_store,
        "dept": dataset_department,
        "temperature": 60.0,
        "fuel_price": 3.0,
        "markdown1": 0.0,
        "markdown2": 0.0,
        "markdown3": 0.0,
        "markdown4": 0.0,
        "markdown5": 0.0,
        "cpi": 220.0,
        "unemployment": 7.0,
        "year": datetime.now().year,
        "month": datetime.now().month,
        "week": datetime.now().isocalendar().week,
        "quarter": (datetime.now().month - 1) // 3 + 1,
        "isholiday": 0,
        "lag_1": baseline_weekly,
        "rolling_4w": baseline_weekly,
    }])[FEATURES]
    weekly_prediction = max(float(model.predict(current)[0]), 0)
    daily_prediction = weekly_prediction / 7
    return {
        "product_id": product_id,
        "product_name": product.name,
        "stock_quantity": stock,
        "forecast_daily_demand": round(daily_prediction, 2),
        "forecast_units": round(daily_prediction * horizon_days, 2),
        "stockout_days": round(stock / daily_prediction, 2) if daily_prediction else None,
        "method": "trained_hist_gradient_boosting",
        "dataset_profile": {"store": dataset_store, "department": dataset_department},
    }
