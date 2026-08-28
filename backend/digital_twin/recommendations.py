from sqlalchemy.orm import Session

from app.models.product import Product

from ml.forecast_service import ml_forecast
from .forecast import forecast_daily_demand
from .scenarios import run_scenario
from .service import get_twin_state
from .simulation import run_simulation


def _normalize_row(row: dict) -> dict:
    demand = (
        row.get("projected_daily_demand")
        or row.get("average_daily_demand")
        or row.get("forecast_daily_demand")
        or 0
    )
    stockout_days = row.get("stockout_days")
    if stockout_days is None and demand > 0:
        stockout_days = row.get("stock_quantity", 0) / demand
    return {
        "product_id": row["product_id"],
        "product_name": row["product_name"],
        "stock_quantity": row.get("stock_quantity", 0),
        "demand": float(demand),
        "stockout_days": stockout_days,
        "projected_revenue": row.get("projected_revenue") or row.get("projected_revenue_for_period"),
        "source": row,
    }


def _classify(stockout_days, demand: float, days: int) -> str:
    if demand <= 0 or stockout_days is None:
        return "NO_DATA"
    if stockout_days <= days:
        return "HIGH"
    if stockout_days <= 2 * days:
        return "MEDIUM"
    return "LOW"


def _build_recommendations(db: Session, rows: list[dict], days: int, scenario: str | None = None) -> list[dict]:
    recommendations = []

    for row in rows:
        item = _normalize_row(row)
        product_id = item["product_id"]
        name = item["product_name"]
        source = item["source"]
        risk = _classify(item["stockout_days"], item["demand"], days)

        if risk == "NO_DATA":
            recommendations.append({
                "product_id": product_id,
                "product": name,
                "risk_level": risk,
                "priority": "LOW",
                "recommendation": f"No sales history yet for {name}; forecasting is not possible.",
                "reason": "No recorded demand is available, so stock-out risk cannot be assessed.",
                "suggested_action": "collect_data",
            })
            continue

        if risk == "HIGH":
            recommendation = f"Restock {name} urgently; it is expected to stock out in about {item['stockout_days']:.1f} day(s)."
            reason = f"Projected demand outpaces current stock within the {days}-day outlook."
            action = "restock_now"
        elif risk == "MEDIUM":
            recommendation = f"Plan replenishment for {name} before stock runs low."
            reason = f"Stock is projected to last about {item['stockout_days']:.1f} day(s), inside the {days}-day planning window."
            action = "plan_replenishment"
        else:
            recommendation = f"No immediate action is needed for {name}."
            reason = f"Projected stock covers about {item['stockout_days']:.1f} day(s), beyond the {days}-day outlook."
            action = "no_action"

        if scenario == "supplier_delay" and risk in ("HIGH", "MEDIUM"):
            action = "expedite_replenishment"
            recommendation = f"Expedite replenishment for {name}; the supplier delay will otherwise cause a stock-out."
            reason = (
                f"A {source.get('delay_days')}-day supplier delay can lose about "
                f"{source.get('lost_units_before_restock')} unit(s) before restock. {reason}"
            )
        elif scenario == "promotion" and risk == "HIGH":
            action = "pre_stock_promotion"
            recommendation = f"Increase stock for {name} before the promotion to avoid stock-outs."
            reason = (
                f"The {source.get('discount_percent')}% discount lifts projected demand beyond "
                f"current stock within the {days}-day window."
            )
        elif scenario == "price_change":
            product = db.query(Product).filter(Product.id == product_id).first()
            if product:
                baseline = forecast_daily_demand(db, product_id, days)
                baseline_revenue = baseline["forecast_daily_demand"] * days * product.price
                projected_revenue = item["projected_revenue"]
                if baseline_revenue > 0 and projected_revenue is not None:
                    delta_pct = (projected_revenue - baseline_revenue) / baseline_revenue * 100
                    if abs(delta_pct) >= 10:
                        direction = "increase" if delta_pct > 0 else "decrease"
                        action = "evaluate_pricing"
                        recommendation = (
                            f"Review pricing for {name}; the price change shifts projected revenue "
                            f"{direction} by {abs(delta_pct):.1f}%."
                        )
                        reason = (
                            f"Price change of {source.get('price_change_percent')}% moves projected revenue "
                            f"from {baseline_revenue:.2f} to {projected_revenue:.2f} over {days} day(s)."
                        )

        recommendations.append({
            "product_id": product_id,
            "product": name,
            "risk_level": risk,
            "priority": risk,
            "recommendation": recommendation,
            "reason": reason,
            "suggested_action": action,
        })

    return recommendations


def _summary(recommendations: list[dict]) -> dict:
    return {
        "high_risk": sum(1 for r in recommendations if r["priority"] == "HIGH"),
        "medium_risk": sum(1 for r in recommendations if r["priority"] == "MEDIUM"),
        "low_risk": sum(1 for r in recommendations if r["priority"] == "LOW" and r["risk_level"] != "NO_DATA"),
        "no_data": sum(1 for r in recommendations if r["risk_level"] == "NO_DATA"),
    }


def _response(db: Session, rows: list[dict], days: int) -> dict:
    recommendations = _build_recommendations(db, rows, days)
    return {
        "days": days,
        "recommendations": recommendations,
        "summary": _summary(recommendations),
    }


def recommend_products(db: Session, days: int = 7) -> dict:
    rows = []
    for product in get_twin_state(db):
        forecast = forecast_daily_demand(db, product["product_id"], days)
        rows.append({
            **product,
            "projected_daily_demand": forecast["forecast_daily_demand"],
        })
    return _response(db, rows, days)


def recommend_products_ml(db: Session, days: int = 7) -> dict:
    rows = []
    method = None
    for product in get_twin_state(db):
        forecast = ml_forecast(db, product["product_id"], days)
        if "error" in forecast:
            continue
        method = forecast["method"]
        rows.append({
            **product,
            "projected_daily_demand": forecast["forecast_daily_demand"],
            "stockout_days": forecast["stockout_days"],
        })
    result = _response(db, rows, days)
    result["method"] = method
    return result


def recommend_for_scenario(db: Session, request) -> dict:
    if request.scenario == "demand_increase":
        result = run_simulation(db, request.scenario, request.increase_percent, request.days)
    else:
        result = run_scenario(db, request)

    recommendations = _build_recommendations(
        db,
        result["products"],
        request.days,
        scenario=request.scenario,
    )
    return {
        "days": request.days,
        "scenario": request.scenario,
        "recommendations": recommendations,
        "summary": _summary(recommendations),
    }