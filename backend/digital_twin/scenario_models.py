from pydantic import BaseModel, Field


class ScenarioRequest(BaseModel):
    scenario: str
    product_id: int | None = None
    increase_percent: float = Field(default=0, ge=0)
    days: int = Field(default=7, ge=1)
    delay_days: int = Field(default=0, ge=0)
    discount_percent: float = Field(default=0, ge=0, le=100)
    price_change_percent: float = 0


class TwinQuestion(BaseModel):
    question: str | None = Field(default=None, min_length=1)
    message: str | None = Field(default=None, min_length=1)
