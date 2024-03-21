from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, Integer

from app.db.base import Base

class User(Base):
    __tablename__ = "users"

    user_uid = Column(Integer, primary_key=True, nullable=False)
    email = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, nullable=True, onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = Column(DateTime, nullable=True)