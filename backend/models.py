from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    token_balance = Column(Float, default=5.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    transactions = relationship("Transaction", back_populates="user")


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    category = Column(String)
    base_price = Column(Float, nullable=False)
    demand_index = Column(Float, default=1.0)
    quality_score = Column(Float, default=0.8)
    scarcity_factor = Column(Float, default=1.0)
    size_mb = Column(Integer, default=100)
    records_count = Column(Integer, default=1000)
    tags = Column(String)  # comma-separated

    @property
    def dynamic_price(self) -> float:
        raw = self.base_price * self.demand_index * self.quality_score * self.scarcity_factor
        return round(raw, 2)


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)
    transaction_type = Column(String, nullable=False)  # "reward" | "purchase" | "refund"
    reason = Column(String)
    tx_hash = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="transactions")
