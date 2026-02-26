from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Dataset
from schemas import DatasetOut
from datasets.service import seed_datasets
from auth.utils import get_current_user
from models import User
from blockchain.mock import deduct_tokens

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.get("", response_model=list[DatasetOut])
def list_datasets(db: Session = Depends(get_db)):
    seed_datasets(db)
    datasets = db.query(Dataset).all()
    return [
        DatasetOut(
            id=d.id,
            name=d.name,
            description=d.description,
            category=d.category,
            base_price=d.base_price,
            dynamic_price=d.dynamic_price,
            demand_index=d.demand_index,
            quality_score=d.quality_score,
            scarcity_factor=d.scarcity_factor,
            size_mb=d.size_mb,
            records_count=d.records_count,
            tags=d.tags,
        )
        for d in datasets
    ]


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(dataset_id: int, db: Session = Depends(get_db)):
    seed_datasets(db)
    d = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return DatasetOut(
        id=d.id,
        name=d.name,
        description=d.description,
        category=d.category,
        base_price=d.base_price,
        dynamic_price=d.dynamic_price,
        demand_index=d.demand_index,
        quality_score=d.quality_score,
        scarcity_factor=d.scarcity_factor,
        size_mb=d.size_mb,
        records_count=d.records_count,
        tags=d.tags,
    )


@router.post("/{dataset_id}/download")
def download_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    seed_datasets(db)
    d = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Dataset not found")

    price = d.dynamic_price
    if current_user.token_balance < price:
        raise HTTPException(
            status_code=402,
            detail={
                "message": "Insufficient token balance",
                "required": price,
                "balance": current_user.token_balance,
                "shortfall": round(price - current_user.token_balance, 2),
            },
        )
    deduct_tokens(db, current_user.id, price, f"Purchase: {d.name}")
    db.refresh(current_user)
    return {
        "success": True,
        "message": f"Dataset '{d.name}' downloaded successfully!",
        "tokens_spent": price,
        "new_balance": current_user.token_balance,
        "download_url": f"/static/datasets/{dataset_id}.zip",
    }
