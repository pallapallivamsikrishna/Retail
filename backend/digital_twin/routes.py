from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db

from .models import DemandIncreaseScenario
from .forecast import forecast_daily_demand
from .chatbot import answer_question
from ml.forecast_service import ml_forecast
from .recommendations import recommend_for_scenario, recommend_products, recommend_products_ml
from .scenario_models import ScenarioRequest, TwinQuestion
from .scenarios import run_scenario
from .service import get_twin_state
from .simulation import run_simulation

router = APIRouter(prefix="/digital-twin", tags=["Digital Twin"])
chat_router = APIRouter(prefix="/api", tags=["Chat"])


@router.get("/state")
def twin_state(db: Session = Depends(get_db)):
    return {"products": get_twin_state(db)}


@router.post("/simulate")
def simulate(scenario: DemandIncreaseScenario, db: Session = Depends(get_db)):
    return run_simulation(
        db,
        scenario.scenario,
        scenario.increase_percent,
        scenario.days,
    )


@router.get("/forecast/{product_id}")
def forecast(product_id: int, days: int = 7, db: Session = Depends(get_db)):
    return forecast_daily_demand(db, product_id, days)


@router.get("/ml-forecast/{product_id}")
def trained_forecast(product_id: int, days: int = 7, db: Session = Depends(get_db)):
    return ml_forecast(db, product_id, days)


@router.post("/scenario")
def scenario(request: ScenarioRequest, db: Session = Depends(get_db)):
    return run_scenario(db, request)


@router.get("/recommendations")
def recommendations(days: int = 7, db: Session = Depends(get_db)):
    return recommend_products(db, days)


@router.get("/recommendations/ml")
def recommendations_ml(days: int = 7, db: Session = Depends(get_db)):
    return recommend_products_ml(db, days)


@router.post("/recommendations/scenario")
def recommendations_scenario(request: ScenarioRequest, db: Session = Depends(get_db)):
    return recommend_for_scenario(db, request)


@router.post("/ask")
def ask_twin(question: TwinQuestion, db: Session = Depends(get_db)):
    return answer_question(db, question.question or question.message or "")


@chat_router.post("/chat")
def chat(question: TwinQuestion, db: Session = Depends(get_db)):
    return answer_question(db, question.question or question.message or "")
