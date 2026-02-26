import random
import hashlib
import time
from sqlalchemy.orm import Session
from models import Transaction, User


def generate_tx_hash(user_id: int, amount: float, reason: str) -> str:
    """Simulate a blockchain transaction hash."""
    seed = f"{user_id}:{amount}:{reason}:{time.time()}"
    return "0x" + hashlib.sha256(seed.encode()).hexdigest()


def reward_tokens(db: Session, user_id: int, amount: float, reason: str) -> Transaction:
    """
    Mock smart-contract reward distribution.
    Credits tokens to user and records a Transaction row.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ValueError(f"User {user_id} not found")

    user.token_balance += amount

    tx_hash = generate_tx_hash(user_id, amount, reason)

    tx = Transaction(
        user_id=user_id,
        amount=amount,
        transaction_type="reward",
        reason=reason,
        tx_hash=tx_hash,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


def deduct_tokens(db: Session, user_id: int, amount: float, reason: str) -> Transaction:
    """Mock smart-contract token deduction for dataset purchase."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ValueError(f"User {user_id} not found")
    if user.token_balance < amount:
        raise ValueError("Insufficient token balance")

    user.token_balance -= amount
    tx_hash = generate_tx_hash(user_id, -amount, reason)

    tx = Transaction(
        user_id=user_id,
        amount=-amount,
        transaction_type="purchase",
        reason=reason,
        tx_hash=tx_hash,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx
