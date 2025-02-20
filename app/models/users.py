from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, String, DateTime, Integer, func
from sqlalchemy.orm import relationship

from app.db.base import Base

class User(Base):
    __tablename__ = "users"
    __table_args__ = {'schema': 'portal'}

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    name = Column(String(128), nullable=False)
    email = Column(String(128), nullable=False)
    mails_flag = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime,  nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    # return relationships from other models
    agency_users = relationship("AgencyUser", back_populates="user")
    role_users = relationship("UserRole", back_populates="user")
    user_tokens = relationship("UserToken", back_populates="user")
    signatures = relationship("Signature", back_populates="user", primaryjoin="User.email==foreign(Signature.email)")