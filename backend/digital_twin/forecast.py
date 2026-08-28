from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models.sale import Sale


def forecast_daily_demand(db: Session, product_id: int, horizon_days: int) -> dict:
    sales = (
        db.query(Sale)
        .filter(Sale.product_id == product_id)
        .order_by(Sale.sale_date)
        .all()
    )
    daily_totals = defaultdict(float)
    for sale in sales:
        daily_totals[sale.sale_date.date()] += sale.quantity

    if not daily_totals:
        return {
            "product_id": product_id,
            "history_days": 0,
            "forecast_daily_demand": 0,
            "forecast_units": 0,
            "method": "no_history",
        }

    first_day = min(daily_totals)
    last_day = max(daily_totals)
    values = []
    current_day = first_day
    while current_day <= last_day:
        values.append(daily_totals[current_day])
        current_day += timedelta(days=1)

    # Least-squares trend over daily demand; with one point this is the observed rate.
    x_mean = (len(values) - 1) / 2
    y_mean = sum(values) / len(values)
    denominator = sum((index - x_mean) ** 2 for index in range(len(values)))
    slope = (
        sum((index - x_mean) * (value - y_mean) for index, value in enumerate(values)) / denominator
        if denominator
        else 0
    )
    forecast = max(0, y_mean + slope * len(values))
    return {
        "product_id": product_id,
        "history_days": len(values),
        "forecast_daily_demand": round(forecast, 2),
        "forecast_units": round(forecast * horizon_days, 2),
        "method": "linear_trend",
    }
