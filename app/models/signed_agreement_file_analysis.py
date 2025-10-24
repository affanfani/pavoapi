from sqlalchemy import Column, String, JSON, DateTime, Integer, Enum, func
from datetime import datetime, timezone
from enum import Enum as PyEnum
from app.db.base import Base


class AnalysisStatus(PyEnum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"

class SignedAgreementFileAnalysis(Base):
    __tablename__ = "signed_agreement_file_analysis"

    uuid = Column(String(36), primary_key=True, index=True)
    s3_key = Column(String(512), nullable=False)
    application_id = Column(Integer, nullable=True)
    application_uid = Column(Integer, nullable=True)
    sqs_message_id = Column(String(100), nullable=True)
    textract_quote_id = Column(String(50), nullable=True)
    matched_quote_uid = Column(String(36), nullable=True)
    status = Column(
        Enum(
            AnalysisStatus,
            name="analysisstatus",
            values_callable=lambda obj: [e.value for e in obj]
        ), 
        default=AnalysisStatus.PENDING,
        nullable=False
    )
    result = Column(JSON, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = Column(DateTime, nullable=True)
