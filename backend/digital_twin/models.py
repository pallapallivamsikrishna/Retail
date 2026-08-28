from pydantic import BaseModel, Field


class DemandIncreaseScenario(BaseModel):
    scenario: str = "demand_increase"
    increase_percent: float = Field(ge=0)
    days: int = Field(default=7, ge=1)
