from sqlalchemy import JSON  # если используешь PostgreSQL
# или Text, если SQLite
from sqlalchemy import Column, String, Float, DateTime, Text, Integer
from sqlalchemy.sql import func
from .database import Base
import json

class Payment(Base):
    __tablename__ = "payments"

    id = Column(String, primary_key=True, index=True)
    status = Column(String, default="pending")
    amount = Column(Float)
    currency = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    receipt_json = Column(Text)  # строка с json (если SQLite)
    uid = Column(Integer)