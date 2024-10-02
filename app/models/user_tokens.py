from datetime import datetime, timezone

from sqlalchemy import Column, ForeignKey, String, DateTime, Integer, func
from sqlalchemy.orm import relationship

from app.db.base import Base

class UserToken(Base):
    __tablename__ = "user_tokens"
    __table_args__ = {'schema': 'portal'}

    user_id = Column(Integer,ForeignKey('portal.users.id', name='fk_uto_users_id'), primary_key=True, nullable=False)
    token = Column(String(64), primary_key=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime,  nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    # relationships with other models
    from app.models.users import User
    user = relationship("User", back_populates="user_tokens")
    