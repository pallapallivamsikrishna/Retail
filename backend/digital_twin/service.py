from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.inventory import Inventory
from app.models.product import Product
from app.models.sale import Sale


def get_twin_state(db: Session) -> list[dict]:
    products = db.query(Product).order_by(Product.id).all()
    state = []

    for product in products:
        inventory = (
            db.query(Inventory)
            .filter(Inventory.product_id == product.id)
            .first()
        )
        sold_quantity = (
            db.query(func.coalesce(func.sum(Sale.quantity), 0))
            .filter(Sale.product_id == product.id)
            .scalar()
        )
        first_sale_date, last_sale_date = (
            db.query(func.min(Sale.sale_date), func.max(Sale.sale_date))
            .filter(Sale.product_id == product.id)
            .first()
        )
        sales_days = (
            (last_sale_date.date() - first_sale_date.date()).days + 1
            if first_sale_date and last_sale_date
            else 0
        )
        average_daily_demand = (
            float(sold_quantity) / sales_days
            if sales_days > 0
            else 0
        )
        state.append(
            {
                "product_id": product.id,
                "product_name": product.name,
                "sku": product.sku,
                "stock_quantity": inventory.quantity if inventory else 0,
                "recorded_sales_quantity": int(sold_quantity),
                "sales_days": sales_days,
                "average_daily_demand": round(average_daily_demand, 2),
                "price": product.price,
            }
        )

    return state


def simulate_demand_increase(
    db: Session,
    increase_percent: float,
    days: int,
) -> dict:
    state = get_twin_state(db)
    multiplier = 1 + (increase_percent / 100)
    results = []

    for product in state:
        baseline_daily_demand = product["average_daily_demand"]
        projected_daily_demand = baseline_daily_demand * multiplier
        stockout_days = (
            product["stock_quantity"] / projected_daily_demand
            if projected_daily_demand > 0
            else None
        )
        projected_units = projected_daily_demand * days
        projected_revenue = projected_units * product["price"]

        results.append(
            {
                **product,
                "baseline_daily_demand": baseline_daily_demand,
                "projected_daily_demand": round(projected_daily_demand, 2),
                "stockout_days": round(stockout_days, 2) if stockout_days is not None else None,
                "projected_units_for_period": round(projected_units, 2),
                "projected_revenue_for_period": round(projected_revenue, 2),
                "stockout_risk": (
                    "NO_DATA" if baseline_daily_demand == 0
                    else "HIGH" if stockout_days <= days
                    else "LOW"
                ),
            }
        )

    affected_products = sum(
        result["stockout_risk"] == "HIGH" for result in results
    )
    total_revenue = sum(
        result["projected_revenue_for_period"] for result in results
    )

    return {
        "scenario": "demand_increase",
        "increase_percent": increase_percent,
        "days": days,
        "affected_products": affected_products,
        "projected_revenue": round(total_revenue, 2),
        "products": results,
        "assumption": "Baseline daily demand is calculated from recorded sales divided by the calendar days between the first and last sale.",
    }
