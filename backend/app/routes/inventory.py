from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.inventory import Inventory

router = APIRouter(
    prefix="/inventory",
    tags=["Inventory"]
)

@router.get("/low-stock")
def low_stock(db: Session = Depends(get_db)):
    return (
        db.query(Inventory)
        .filter(Inventory.quantity < 20)
        .all()
    )
@router.get("/")
def get_inventory(db: Session = Depends(get_db)):
    return db.query(Inventory).all()


@router.post("/")
def add_inventory(
    product_id: int,
    quantity: int,
    db: Session = Depends(get_db)
):
    if quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be positive"
        )

    item = (
        db.query(Inventory)
        .filter(Inventory.product_id == product_id)
        .first()
    )

    if item:
        item.quantity += quantity
    else:
        item = Inventory(
            product_id=product_id,
            quantity=quantity
        )

        db.add(item)

    db.commit()
    db.refresh(item)

    return item