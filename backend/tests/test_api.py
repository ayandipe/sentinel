import pytest
from httpx import AsyncClient
from main import app


@pytest.mark.asyncio
async def test_health_check():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_score_transaction_unauthorized():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/api/v1/transactions/score", json={
            "transaction_id": "TXN_TEST123",
            "customer_id": "CUST_0000001",
            "timestamp": "2026-01-15T14:30:00Z",
            "amount": 250000,
            "channel": "TRANSFER",
            "beneficiary_bank": "GTBank",
            "beneficiary_account": "0123456789",
            "beneficiary_name": "John Doe",
            "narration": "Invoice payment",
            "device_id": "DEV_ABC12345",
            "location": "Lagos"
        })
        assert response.status_code == 401