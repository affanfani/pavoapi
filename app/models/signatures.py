from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, Integer, func, JSON
from sqlalchemy.orm import relationship

from app.db.base import Base

class Signature(Base):
    __tablename__ = "signatures"
    __table_args__ = {'schema': 'portal'}

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    email = Column(String(128), nullable=True)
    application_uid = Column(String(35), nullable=True)
    signature_file = Column(String(128), nullable=True)
    full_name = Column(String(128), nullable=True)
    job_title = Column(String(128), nullable=True)
    meta_data = Column(JSON, nullable=True) 
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime,  nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    # return relationships from other models
    user = relationship("User", back_populates="signatures", primaryjoin="foreign(Signature.email)==User.email")
