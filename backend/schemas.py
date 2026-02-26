from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# ─── Auth ───────────────────────────────────────────────
class UserCreate(BaseModel):
    username: str
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    token_balance: float
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserOut


# ─── Datasets ───────────────────────────────────────────
class DatasetOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    category: Optional[str]
    base_price: float
    dynamic_price: float
    demand_index: float
    quality_score: float
    scarcity_factor: float
    size_mb: int
    records_count: int
    tags: Optional[str]

    class Config:
        from_attributes = True


# ─── Agent: Pricing ─────────────────────────────────────
class PriceRequest(BaseModel):
    base_price: float
    demand_index: float
    quality_score: float
    scarcity_factor: float


class PriceResponse(BaseModel):
    dynamic_price: float
    formula: str


# ─── Agent: Task ────────────────────────────────────────
class TaskRequest(BaseModel):
    user_balance: float
    dataset_price: float
    dataset_id: int


class TaskOut(BaseModel):
    task_id: str
    title: str
    description: str
    category: str
    required_count: int
    reward_tokens: float
    shortfall: float
    estimated_time: str
    difficulty: str


# ─── Agent: Verify ──────────────────────────────────────
class VerifyRequest(BaseModel):
    task_id: str
    user_id: int
    category: str
    file_count: int
    required_count: int
    reward_tokens: float


class VerifyResponse(BaseModel):
    accepted: bool
    quality_score: float
    rejection_reason: Optional[str]
    tokens_earned: float
    new_balance: float
    tx_hash: Optional[str]
    message: str
    detailed_results: Optional[dict] = None  # Key details of checks


# ─── Transactions ────────────────────────────────────────
class TransactionOut(BaseModel):
    id: int
    amount: float
    transaction_type: str
    reason: Optional[str]
    tx_hash: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class WalletOut(BaseModel):
    balance: float
    transactions: List[TransactionOut]
