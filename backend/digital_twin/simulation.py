from fastapi import HTTPException
from sqlalchemy.orm import Session

from .service import simulate_demand_increase


def run_simulation(db: Session, scenario: str, increase_percent: float, days: int) -> dict:
    if scenario != "demand_increase":
        raise HTTPException(
            status_code=400,
            detail="Only the demand_increase scenario is supported",
        )

    return simulate_demand_increase(db, increase_percent, days)
