from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, Integer

from app.db.base import Base

class Referral(Base):
    __tablename__ = "referrals"
    __table_args__ = {'schema': 'portal'}

    referral_id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    referral_code = Column(String(128), nullable=False)
    email = Column(String(128), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, nullable=True, onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = Column(DateTime, nullable=True)