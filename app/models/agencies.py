from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, String, DateTime, Integer, func, sql
from sqlalchemy.orm import relationship

from app.db.base import Base


class Agency(Base):
    __tablename__ = "agencies"
    __table_args__ = {"schema": "portal"}

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    agency_uid = Column(String(35), nullable=True, index=True)
    name = Column(String(128), nullable=False)
    license_number = Column(String(128), nullable=True)
    license_state = Column(String(2), nullable=True)
    address = Column(String(128), nullable=True)
    city = Column(String(128), nullable=True)
    state = Column(String(2), nullable=True)
    zip = Column(String(5), nullable=True)
    phone = Column(String(16), nullable=True)
    years_in_business = Column(Integer, nullable=True)
    employees = Column(Integer, nullable=True)
    annual_volume = Column(String(20), nullable=True)
    annual_premiums = Column(String(50), nullable=True)
    broker_addon_points = Column(String(50), nullable=True)
    finance_broker_fees = Column(Boolean, server_default=sql.expression.false())
    eo_file = Column(String(256), nullable=True)
    logo_url = Column(String(2000), nullable=True)
    referral_code = Column(String(128), nullable=True)
    approved = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    # return relationships from other models
    agency_users = relationship("AgencyUser", back_populates="agency")
