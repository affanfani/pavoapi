from sqlalchemy import Column, String, DateTime, Integer, func

from app.db.base import Base

class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = {'schema': 'portal'}

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    payment_uid = Column(String(50), nullable=False)
    agency_uid = Column(String(35), nullable=False)
    status = Column(String(10), nullable=False, default='created')
    payment_type = Column(String(50), nullable=False)
    category = Column(String(50), nullable=False)
    transaction = Column(String(50), nullable=False)
    transaction_type = Column(String(50), nullable=False)
    company_name = Column(String(50), nullable=False)
    contact_name = Column(String(50), nullable=False)
    contact_email = Column(String(50), nullable=False)
    phone_number = Column(String(16), nullable=False)
    insured_name = Column(String(50), nullable=False)
    policy_number = Column(String(50), nullable=False)
    carrier_name = Column(String(50), nullable=False)
    coverage_type = Column(String(50), nullable=False)
    policy_holder_address = Column(String(200), nullable=False)
    policy_holder_city = Column(String(50), nullable=False)
    policy_holder_state = Column(String(2), nullable=False)
    policy_holder_zip_code = Column(String(5), nullable=False)
    policy_holder_email = Column(String(50), nullable=False)
    policy_effective_date = Column(String(50), nullable=False)
    payment_description = Column(String(100), nullable=True)
    account_number = Column(String(30), nullable=False)
    memo = Column(String(50), nullable=False)
    payment_amount = Column(Integer, nullable=False)
    due_date = Column(String(50), nullable=False)
    statement_path = Column(String(2000), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime,  nullable=True)
    deleted_at = Column(DateTime, nullable=True)
    