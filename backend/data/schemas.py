from datetime import datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy import Column, String, DateTime, Enum as SQLEnum, Boolean, Text, Integer, Float, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from core.database import Base



class ChannelType(str, Enum):
    POS = "POS"
    TRANSFER = "TRANSFER"
    USSD = "USSD"
    ATM = "ATM"
    WEB = "WEB"
    MOBILE = "MOBILE"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AlertStatus(str, Enum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    CLOSED_FP = "closed_fp"
    CLOSED_TP = "closed_tp"
    ESCALATED = "escalated"


class FraudType(str, Enum):
    BENIGN = "benign"
    STRUCTURING = "structuring"
    SIM_SWAP = "sim_swap"
    ACCOUNT_TAKEOVER = "account_takeover"
    SOCIAL_ENGINEERING = "social_engineering"
    MULE_ACCOUNT = "mule_account"
    INSIDER_FRAUD = "insider_fraud"


class UserRole(str, Enum):
    COMPLIANCE_OFFICER = "compliance_officer"
    FRAUD_ANALYST = "fraud_analyst"
    ML_ENGINEER = "ml_engineer"
    CBN_AUDITOR = "cbn_auditor"
    ADMIN = "admin"


class TransactionInput(BaseModel):
    transaction_id: str = Field(..., min_length=1, max_length=50)
    customer_id: str = Field(..., min_length=1, max_length=50)
    timestamp: datetime
    amount: float = Field(..., gt=0)
    channel: ChannelType
    beneficiary_bank: str = Field(..., min_length=1, max_length=100)
    beneficiary_account: str = Field(..., min_length=10, max_length=10)
    beneficiary_name: str = Field(..., min_length=1, max_length=200)
    narration: Optional[str] = Field(None, max_length=500)
    device_id: str = Field(..., min_length=1, max_length=50)
    location: str = Field(..., min_length=1, max_length=50)


class ScoreResponse(BaseModel):
    transaction_id: str
    anomaly_score: float = Field(..., ge=0, le=1)
    risk_level: RiskLevel
    alert_id: Optional[str] = None
    triggered_rules: List[str] = []
    processing_time_ms: int
    model_version: str


class AlertBase(BaseModel):
    alert_id: str
    transaction_id: str
    customer_id: str
    timestamp: datetime
    amount: float
    anomaly_score: float
    risk_level: RiskLevel
    status: AlertStatus
    assigned_to: Optional[str] = None
    fraud_type_prediction: Optional[FraudType] = None
    confidence: Optional[float] = None


class AlertDetail(AlertBase):
    explanation: Optional[dict] = None
    evidence: Optional[dict] = None


class AlertFeedback(BaseModel):
    analyst_id: str
    decision: str = Field(..., pattern="^(FALSE_POSITIVE|TRUE_POSITIVE|ESCALATE|NEED_MORE_INFO)$")
    reason: str = Field(..., min_length=1, max_length=500)
    confidence: str = Field(..., pattern="^(LOW|MEDIUM|HIGH)$")


class DriftCheckResponse(BaseModel):
    feature: str
    psi: float
    threshold: float
    status: str
    last_checked: datetime


class PredictionDriftResponse(BaseModel):
    ks_statistic: float
    p_value: float
    status: str


class ModelDriftResponse(BaseModel):
    model_version: str
    last_retrained: datetime
    drift_checks: List[DriftCheckResponse]
    prediction_drift: PredictionDriftResponse
    retraining_recommended: bool


class ComplianceReportRequest(BaseModel):
    period: str = Field(..., pattern="^(daily|weekly|monthly|quarterly|annual)$")
    format: str = Field(default="json", pattern="^(json|pdf|csv)$")
    start_date: datetime
    end_date: datetime


class ComplianceReportResponse(BaseModel):
    report_id: str
    period: str
    generated_at: datetime
    summary: dict
    cbn_compliance: dict
    download_url: str


class CBNRequirementMapping(BaseModel):
    section: str
    description: str
    our_feature: str
    status: str
    evidence: str


# Database Models

class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False)
    institution_id = Column(String(50), nullable=False)
    api_key = Column(String(64), unique=True, nullable=True, index=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    alerts = relationship("Alert", back_populates="assignee")


class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transaction_id = Column(String(50), unique=True, nullable=False, index=True)
    customer_id = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    amount = Column(Float, nullable=False)
    channel = Column(SQLEnum(ChannelType), nullable=False)
    beneficiary_bank = Column(String(100), nullable=False)
    beneficiary_account = Column(String(10), nullable=False)
    beneficiary_name = Column(String(200), nullable=False)
    narration = Column(Text, nullable=True)
    device_id = Column(String(50), nullable=False)
    location = Column(String(50), nullable=False)
    anomaly_score = Column(Float, nullable=False)
    risk_level = Column(SQLEnum(RiskLevel), nullable=False)
    is_fraud = Column(Boolean, default=False)
    fraud_type = Column(SQLEnum(FraudType), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index("ix_transactions_customer_timestamp", "customer_id", "timestamp"),
    )


class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_id = Column(String(50), unique=True, nullable=False, index=True)
    transaction_id = Column(String(50), nullable=False, index=True)
    customer_id = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    amount = Column(Float, nullable=False)
    anomaly_score = Column(Float, nullable=False)
    risk_level = Column(SQLEnum(RiskLevel), nullable=False)
    status = Column(SQLEnum(AlertStatus), default=AlertStatus.OPEN, nullable=False)
    assigned_to = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    fraud_type_prediction = Column(SQLEnum(FraudType), nullable=True)
    confidence = Column(Float, nullable=True)
    explanation = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    assignee = relationship("User", back_populates="alerts")


class DriftCheck(Base):
    __tablename__ = "drift_checks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    feature_name = Column(String(100), nullable=False, index=True)
    psi = Column(Float, nullable=False)
    threshold = Column(Float, nullable=False)
    status = Column(String(20), nullable=False)
    checked_at = Column(DateTime, default=datetime.utcnow, index=True)


class PredictionDrift(Base):
    __tablename__ = "prediction_drift"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ks_statistic = Column(Float, nullable=False)
    p_value = Column(Float, nullable=False)
    status = Column(String(20), nullable=False)
    checked_at = Column(DateTime, default=datetime.utcnow, index=True)


class Feedback(Base):
    __tablename__ = "feedback"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_id = Column(String(50), nullable=False, index=True)
    analyst_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    decision = Column(String(20), nullable=False)
    reason = Column(Text, nullable=False)
    confidence = Column(String(10), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class ComplianceReport(Base):
    __tablename__ = "compliance_reports"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(String(50), unique=True, nullable=False, index=True)
    period = Column(String(20), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    format = Column(String(10), nullable=False)
    summary = Column(Text, nullable=False)  # JSON
    cbn_compliance = Column(Text, nullable=False)  # JSON
    file_path = Column(String(500), nullable=True)
    generated_at = Column(DateTime, default=datetime.utcnow)

# ============================================================
# ALERT FEEDBACK REQUEST SCHEMA (Pydantic)
# ============================================================

class FeedbackCreate(BaseModel):
    """Request body for submitting analyst feedback on an alert."""
    alert_id: str = Field(..., description="ID of the alert being reviewed")
    feedback: str = Field(
        ...,
        description="One of: FALSE_POSITIVE, TRUE_POSITIVE, ESCALATE, NEEDS_REVIEW",
    )
    notes: Optional[str] = Field(None, max_length=2000, description="Analyst notes")
    analyst_id: str = Field(..., description="ID of the analyst submitting feedback")

    model_config = {"protected_namespaces": ()}

    # ============================================================
# ALERT FEEDBACK REQUEST SCHEMA
# ============================================================

class FeedbackCreate(BaseModel):
    """Request body for submitting analyst feedback on an alert."""
    alert_id: str = Field(..., description="ID of the alert being reviewed")
    feedback: str = Field(
        ...,
        description="One of: FALSE_POSITIVE, TRUE_POSITIVE, ESCALATE, NEEDS_REVIEW",
    )
    notes: Optional[str] = Field(None, max_length=2000, description="Analyst notes")
    analyst_id: str = Field(..., description="ID of the analyst submitting feedback")

    model_config = {"protected_namespaces": ()}