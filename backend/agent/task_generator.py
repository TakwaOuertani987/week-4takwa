import uuid
import math
from fastapi import APIRouter, Depends, HTTPException
from schemas import TaskRequest, TaskOut

router = APIRouter(prefix="/agent", tags=["agent"])

# Task pool - chosen to cover common shortfall ranges
# Task pool - exclusively image missions for CLIP verification rigor
TASK_POOL = [
    {
        "title": "Dataset Upload: Canine Vision",
        "description": "Upload a comprehensive dataset of dog images. Focus on variety in breeds and lighting for robust model training.",
        "category": "images",
        "required_count": 20,
        "reward_tokens": 5.0,
        "estimated_time": "15–30 min",
        "difficulty": "Easy",
    },
    {
        "title": "Dataset Upload: Urban Street Scenes",
        "description": "Contribute a dataset of 50 high-quality urban photos (buildings, streets). High-resolution data is required.",
        "category": "images",
        "required_count": 50,
        "reward_tokens": 15.0,
        "estimated_time": "45–60 min",
        "difficulty": "Medium",
    },
    {
        "title": "Dataset Upload: Nature & Wildlife",
        "description": "Provide a nature dataset of 100 images. Professional-grade wildlife captures preferred for scientific use.",
        "category": "images",
        "required_count": 100,
        "reward_tokens": 25.0,
        "estimated_time": "1–2 hours",
        "difficulty": "Hard",
    },
    {
        "title": "Dataset Upload: Satellite Imagery",
        "description": "Upload a batch of 30 satellite-style terrain images for geospatial analysis datasets.",
        "category": "images",
        "required_count": 30,
        "reward_tokens": 10.0,
        "estimated_time": "30–45 min",
        "difficulty": "Medium",
    },
    {
        "title": "Dataset Upload: Industrial Equipment",
        "description": "Contribute 40 technical photos for an industrial monitoring dataset. Clear mechanical details are essential.",
        "category": "images",
        "required_count": 40,
        "reward_tokens": 20.0,
        "estimated_time": "1 hour",
        "difficulty": "Medium",
    },
]


def pick_best_task(shortfall: float) -> dict:
    """
    Pick the task whose reward best covers the shortfall.
    Prefer the cheapest task that still covers shortfall.
    If none covers it, return the highest-reward task.
    """
    covering = [t for t in TASK_POOL if t["reward_tokens"] >= shortfall]
    if covering:
        return min(covering, key=lambda t: t["reward_tokens"])
    return max(TASK_POOL, key=lambda t: t["reward_tokens"])


@router.post("/task", response_model=TaskOut)
def generate_task(payload: TaskRequest):
    """
    Generates a data-collection mission when user balance < dataset price.
    """
    shortfall = round(payload.dataset_price - payload.user_balance, 2)
    if shortfall <= 0:
        raise HTTPException(status_code=400, detail="User already has sufficient balance")

    task_data = pick_best_task(shortfall)
    task_id = str(uuid.uuid4())

    return TaskOut(
        task_id=task_id,
        shortfall=shortfall,
        **task_data,
    )
