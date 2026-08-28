from pydantic import BaseModel
from datetime import datetime


class SaleCreate(BaseModel):
    customer_id: int
    product_id: int
    quantity: int
    sale_date: datetime | None = None