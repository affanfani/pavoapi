from datetime import datetime, timezone

from sqlalchemy import Column, String, Integer, DateTime

from app.db.base import Base
from datetime import datetime

class StytchRequest(Base):
    __tablename__ = "stytch_requests"

    request_id = Column(Integer, primary_key=True, nullable=False)
    endpoint = Column(String(128), nullable=False)
    query_string = Column(String, nullable=True)
    request_data = Column(String, nullable=True)
    return_code = Column(Integer, nullable=False)
    response_data = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, nullable=True, onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = Column(DateTime, nullable=True)