from sqlalchemy.orm import Session
from fastapi import HTTPException
import logging, json
from app.core.redis_client import redis_client
from app.core.config import settings
from app.core.security import REFRESH_TOKEN_EXPIRE_DAYS, hash_token, require_admin
from app.repository.user_repo import (
    create_user,
    get_user_by_email,
    get_users,
    search_users,
    deactivate_user,
)
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token
from sqlalchemy.exc import IntegrityError


logger = logging.getLogger(__name__)


def register_user(db, email: str, password: str):
    existing_user = get_user_by_email(db, email)
    
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")

    hashed_password = hash_password(password)

    try:
        user = create_user(db, email, hashed_password)
        logger.info("User registered: %s", email)
        return user
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="User already exists")


def login_user(db: Session, email: str, password: str):
    user = get_user_by_email(db, email)
    

    if not user or not verify_password(password, user.password):
        raise HTTPException(status_code=400, detail="Invalid credentials")

    access_token = create_access_token({
        "sub": str(user.id),
        "role": user.role
    })

    refresh_token = create_refresh_token({
        "sub": str(user.id)
    })

    hashed = hash_token(refresh_token)

    key = f"refresh:{user.id}"

    redis_client.setex(
        key,
        settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        hashed
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


def list_users(db, page: int, limit: int):
    cache_key = f"users:page:{page}:limit:{limit}"

    #Try cache
    cached = redis_client.get(cache_key)
    if cached:
        return json.loads(cached)

    #cache miss -> db
    skip = (page - 1) * limit
    users = get_users(db, skip, limit)

    #serialize (simple)
    result = [
        {"id": u.id, "email": u.email, "role": u.role}
        for u in users
    ]

    #store in redis
    redis_client.setex(cache_key, settings.CACHE_TTL, json.dumps(result))

    return result


def search_user_by_email(db, email: str):
    return search_users(db, email)


def delete_user(db, user_id: int):
    user = deactivate_user(db, user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    for key in redis_client.scan_iter("users:*"):
        redis_client.delete(key)

    return user