
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from pymongo import MongoClient


# ----------------------------------------
# 1. Load environment variables
# ----------------------------------------

load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is missing from .env")


# ----------------------------------------
# 2. MongoDB connection
# ----------------------------------------

client = MongoClient("mongodb://localhost:27017/")

db = client["training_center"]

users_collection = db["users"]


# ----------------------------------------
# 3. Password hashing configuration
# ----------------------------------------

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


def hash_password(password: str) -> str:
    """Convert a plain password into a secure hash."""

    return pwd_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """Compare a password against its stored hash."""

    return pwd_context.verify(
        plain_password,
        hashed_password
    )


# ----------------------------------------
# 4. JWT token generation
# ----------------------------------------

def create_access_token(data: dict) -> str:
    """Generate a signed JWT access token."""

    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# ----------------------------------------
# 5. OAuth2 token configuration
# ----------------------------------------

bearer_scheme = HTTPBearer()

# ----------------------------------------
# 6. Authenticate JWT and identify user
# ----------------------------------------

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    """Validate JWT and return the authenticated user."""

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        token = credentials.credentials

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get("sub")

        if not user_id:
            raise credentials_exception

    except JWTError:
        raise credentials_exception

    user = users_collection.find_one(
        {"user_id": user_id},
        {"_id": 0, "password_hash": 0}
    )

    if user is None:
        raise credentials_exception

    return user
