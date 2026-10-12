import asyncio
import uuid
from datetime import datetime, timedelta
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select

from core.config import settings
from core.database import Base
from data.schemas import User, UserRole, Alert, AlertStatus, RiskLevel, FraudType


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def seed_database():
    engine = create_async_engine(settings.DATABASE_URL, echo=True)
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with AsyncSessionLocal() as db:
        # Create demo users
        users_data = [
            {
                "email": "compliance_officer@demo.bank",
                "password": "Demo@2026!",
                "full_name": "Adaeze Okonkwo",
                "role": UserRole.COMPLIANCE_OFFICER,
                "institution_id": "DEMO_BANK",
            },
            {
                "email": "fraud_analyst@demo.bank",
                "password": "Demo@2026!",
                "full_name": "Chinedu Eze",
                "role": UserRole.FRAUD_ANALYST,
                "institution_id": "DEMO_BANK",
            },
            {
                "email": "ml_engineer@demo.bank",
                "password": "Demo@2026!",
                "full_name": "Fatima Bello",
                "role": UserRole.ML_ENGINEER,
                "institution_id": "DEMO_BANK",
            },
            {
                "email": "cbn_auditor@cbn.gov.ng",
                "password": "Demo@2026!",
                "full_name": "CBN Auditor",
                "role": UserRole.CBN_AUDITOR,
                "institution_id": "CBN",
            },
        ]
        
        for user_data in users_data:
            existing = await db.execute(select(User).where(User.email == user_data["email"]))
            if not existing.scalar_one_or_none():
                user = User(
                    email=user_data["email"],
                    hashed_password=pwd_context.hash(user_data["password"]),
                    full_name=user_data["full_name"],
                    role=user_data["role"],
                    institution_id=user_data["institution_id"],
                    api_key=f"sk_{uuid.uuid4().hex[:32]}" if user_data["role"] == UserRole.CBN_AUDITOR else None,
                )
                db.add(user)
        
        # Create sample alerts
        risk_levels = [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]
        statuses = [AlertStatus.OPEN, AlertStatus.INVESTIGATING, AlertStatus.CLOSED_FP, AlertStatus.CLOSED_TP, AlertStatus.ESCALATED]
        fraud_types = [FraudType.STRUCTURING, FraudType.SIM_SWAP, FraudType.ACCOUNT_TAKEOVER, FraudType.MULE_ACCOUNT]
        
        for i in range(50):
            alert = Alert(
                alert_id=f"ALRT_{uuid.uuid4().hex[:12].upper()}",
                transaction_id=f"TXN_{uuid.uuid4().hex[:12].upper()}",
                customer_id=f"CUST_{i:07d}",
                timestamp=datetime.utcnow() - timedelta(hours=i * 2),
                amount=round(100000 + (i * 50000), -2),
                anomaly_score=0.5 + (i % 50) / 100,
                risk_level=risk_levels[i % 4],
                status=statuses[i % 5],
                fraud_type_prediction=fraud_types[i % 4],
                confidence=0.7 + (i % 30) / 100,
            )
            db.add(alert)
        
        await db.commit()
        print("Database seeded successfully!")


if __name__ == "__main__":
    asyncio.run(seed_database())