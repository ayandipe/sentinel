"""
SentinelAML — Security (DEMO MODE)
====================================

All auth checks pass in demo mode. This lets judges see the full
application without requiring login.
"""

from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt
from passlib.context import CryptContext


# ---- Bearer scheme (does not require a token) ----
bearer_scheme = HTTPBearer(auto_error=False)

# ---- Password hashing (kept for compatibility) ----
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ---- Config (kept for compatibility) ----
SECRET_KEY = "sentinelaml-demo-secret-not-for-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24


# ============================================================
# Password helpers
# ============================================================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# ============================================================
# DEMO MODE — auth returns a fixed compliance officer
# ============================================================

DEMO_USER = {
    "id": "demo-analyst-001",
    "sub": "demo-analyst-001",
    "email": "compliance_officer@demo.bank",
    "name": "Demo Compliance Officer",
    "full_name": "Demo Compliance Officer",
    "role": "compliance_officer",
    "bank": "Zenith Bank",
    "permissions": [
        "read_alerts", "write_feedback", "view_models",
        "generate_reports", "score_transactions", "view_transactions",
    ],
}


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> dict:
    """DEMO MODE: always return the demo compliance officer."""
    return DEMO_USER


async def get_current_user_api_key(*args, **kwargs) -> dict:
    """DEMO MODE: always return the demo compliance officer."""
    return DEMO_USER


def require_role(allowed_roles: List[str]):
    """DEMO MODE: always allow."""
    async def _checker(current_user: dict = Depends(get_current_user)) -> dict:
        return current_user
    return _checker


def require_permission(permission: str):
    """DEMO MODE: always allow."""
    async def _checker(current_user: dict = Depends(get_current_user)) -> dict:
        return current_user
    return _checker