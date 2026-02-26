from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from schemas import PriceRequest, PriceResponse
from models import Dataset

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/price", response_model=PriceResponse)
def compute_price(payload: PriceRequest):
    """
    Dynamic pricing formula:
      Price = Base × Demand × Quality × Scarcity
    """
    price = (
        payload.base_price
        * payload.demand_index
        * payload.quality_score
        * payload.scarcity_factor
    )
    formula = (
        f"{payload.base_price} × {payload.demand_index} × "
        f"{payload.quality_score} × {payload.scarcity_factor} = {round(price, 2)}"
    )
    return PriceResponse(dynamic_price=round(price, 2), formula=formula)
