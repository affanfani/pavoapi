from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, Integer, func

from app.db.base import Base

class Referral(Base):
    __tablename__ = "referrals"
    __table_args__ = {'schema': 'portal'}

    referral_id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    referral_code = Column(String(128), nullable=False)
    email = Column(String(128), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime,  nullable=True)
    deleted_at = Column(DateTime, nullable=True)