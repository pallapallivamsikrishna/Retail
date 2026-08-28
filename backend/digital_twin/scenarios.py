from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.inventory import Inventory
from app.models.product import Product

from .forecast import forecast_daily_demand


def _products(db: Session, product_id: int | None):
    query = db.query(Product)
    if product_id is not None:
        query = query.filter(Product.id == product_id)
    products = query.order_by(Product.id).all()
    if product_id is not None and not products:
        raise HTTPException(status_code=404, detail="Product not found")
    return products


def run_scenario(db: Session, request) -> dict:
    supported = {"supplier_delay", "promotion", "price_change"}
    if request.scenario not in supported:
        raise HTTPException(status_code=400, detail=f"Supported scenarios: {', '.join(sorted(supported))}")

    results = []
    for product in _products(db, request.product_id):
        inventory = db.query(Inventory).filter(Inventory.product_id == product.id).first()
        stock = inventory.quantity if inventory else 0
        forecast = forecast_daily_demand(db, product.id, request.days)
        demand = forecast["forecast_daily_demand"]
        price = product.price
        details = {}

        if request.scenario == "supplier_delay":
            lost_units = round(demand * request.delay_days, 2)
            projected_stock = round(max(0, stock - lost_units), 2)
            details = {"delay_days": request.delay_days, "lost_units_before_restock": lost_units}
        elif request.scenario == "promotion":
            demand *= 1 + request.discount_percent / 100
            price *= 1 - request.discount_percent / 100
            projected_stock = round(max(0, stock - demand * request.days), 2)
            details = {"discount_percent": request.discount_percent}
        else:
            demand *= max(0, 1 - (request.price_change_percent / 100) * 0.5)
            price *= 1 + request.price_change_percent / 100
            projected_stock = round(max(0, stock - demand * request.days), 2)
            details = {"price_change_percent": request.price_change_percent, "elasticity": 0.5}

        results.append({
            "product_id": product.id,
            "product_name": product.name,
            "stock_quantity": stock,
            "projected_daily_demand": round(demand, 2),
            "projected_stock": projected_stock,
            "stockout_risk": "HIGH" if demand > 0 and projected_stock <= 0 else "LOW",
            "projected_revenue": round(demand * request.days * price, 2),
            **details,
        })

    return {"scenario": request.scenario, "days": request.days, "products": results}
