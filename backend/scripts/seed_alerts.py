"""Seed the database with demo alerts for the hackathon pitch."""

import asyncio
from datetime import datetime, timedelta
import uuid

from core.database import async_session_maker
from data.schemas import Alert, AlertStatus, RiskLevel


DEMO_ALERTS = [
    {
        "transaction_id": "TXN-DEMO-001",
        "customer_id": "CUST_0000042",
        "risk_score": 0.98,
        "risk_level": RiskLevel.CRITICAL,
        "status": AlertStatus.OPEN,
        "summary": "🚨 FLAGGED: Amount is 33x customer's median + structuring-typical range ₦4.9M–₦4.99M",
        "cbn_reason_codes": ["AML-004", "AML-008"],
    },
    {
        "transaction_id": "TXN-DEMO-002",
        "customer_id": "CUST_0000187",
        "risk_score": 0.92,
        "risk_level": RiskLevel.HIGH,
        "status": AlertStatus.INVESTIGATING,
        "summary": "🚨 FLAGGED: USSD transaction near daily limit + new device detected",
        "cbn_reason_codes": ["AML-015", "AML-007"],
    },
    {
        "transaction_id": "TXN-DEMO-003",
        "customer_id": "CUST_0000213",
        "risk_score": 0.78,
        "risk_level": RiskLevel.HIGH,
        "status": AlertStatus.OPEN,
        "summary": "🚨 FLAGGED: Beneficiary bank atypical + amount 8x customer average",
        "cbn_reason_codes": ["AML-018", "AML-008"],
    },
    {
        "transaction_id": "TXN-DEMO-004",
        "customer_id": "CUST_0000091",
        "risk_score": 0.65,
        "risk_level": RiskLevel.MEDIUM,
        "status": AlertStatus.ESCALATED,
        "summary": "⚠️ Amount deviates 6σ from customer baseline",
        "cbn_reason_codes": ["AML-008"],
    },
    {
        "transaction_id": "TXN-DEMO-005",
        "customer_id": "CUST_0000302",
        "risk_score": 0.55,
        "risk_level": RiskLevel.MEDIUM,
        "status": AlertStatus.OPEN,
        "summary": "⚠️ Multiple counterparties in 24h — possible mule activity",
        "cbn_reason_codes": ["AML-012"],
    },
]


async def main():
    async with async_session_maker() as session:
        for i, alert_data in enumerate(DEMO_ALERTS):
            alert = Alert(
                alert_id=f"ALERT-DEMO-{i+1:03d}",
                transaction_id=alert_data["transaction_id"],
                customer_id=alert_data["customer_id"],
                risk_score=alert_data["risk_score"],
                risk_level=alert_data["risk_level"],
                status=alert_data["status"],
                summary=alert_data["summary"],
                cbn_reason_codes=alert_data["cbn_reason_codes"],
                created_at=datetime.utcnow() - timedelta(hours=i * 3),
            )
            session.add(alert)
        await session.commit()
        print(f"✅ Seeded {len(DEMO_ALERTS)} demo alerts")


if __name__ == "__main__":
    asyncio.run(main())