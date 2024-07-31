from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, String, DateTime, Integer, func
from sqlalchemy.orm import relationship

from app.db.base import Base

class Role(Base):
    __tablename__ = "roles"
    __table_args__ = {'schema': 'portal'}

    id = Column(Integer, primary_key=True, nullable=False)
    name = Column(String(50), nullable=False)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime,  nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    # return relationships from other models
    role_users = relationship("UserRole", back_populates="role")