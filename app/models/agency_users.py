from datetime import datetime, timezone

from sqlalchemy import Column, ForeignKey, String, DateTime, Integer, func
from sqlalchemy.orm import relationship

from app.db.base import Base

class AgencyUser(Base):
    __tablename__ = "agency_users"
    __table_args__ = {'schema': 'portal'}

    agency_id = Column(Integer,ForeignKey('agencies.id', name='fk_agcusr_agencies_id'), primary_key=True, nullable=False)
    user_id = Column(Integer, ForeignKey('users.id', name='fk_agcusr_users_id'), primary_key=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime,  nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    # relationships with other models
    agency = relationship("Agency", back_populates="agency_users")
    user = relationship("User", back_populates="agency_users")