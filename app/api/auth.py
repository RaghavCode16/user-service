from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt, JWTError
from sqlalchemy.orm import Session

# Internal - Core & Config
from app.core.config import settings, TESTING
from app.core.redis_client import redis_client
from app.core.security import (
    SECRET_KEY, 
    ALGORITHM, 
    create_access_token, 
    create_refresh_token, 
    get_current_user,
    hash_token
)
from app.core.limiter import limiter

# Internal - Database & Services
from app.db.session import get_db
from app.repository.user_repo import get_user_by_id
from app.services.user_service import register_user, login_user
from app.schemas.auth import LoginRequest, RegisterRequest, RefreshTokenRequest


router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register")
def register_api(data: RegisterRequest, db: Session = Depends(get_db)):
    user = register_user(db, data.email, data.password)
    return {"id": user.id, "email": user.email}


@router.post("/login")
@limiter.limit("5/minute")
def login_api(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    return login_user(db, form_data.username, form_data.password)

@router.post("/refresh")
def refresh_token_api(
    data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    try:
        token = data.refresh_token

        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token")

        user_id = payload.get("sub")

        user = get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        key =f"refresh:{user_id}"
        stored_hash = redis_client.get(key)
        incoming_hash = hash_token(token)

        if stored_hash != incoming_hash:
            redis_client.delete(key)
            raise HTTPException(status_code=401, detail="Token reuse detected")

        #rotation starts
        redis_client.delete(key)  #invalidate old token

        new_refresh = create_refresh_token({
            "sub": user_id
        })

        new_hash = hash_token(new_refresh)

        redis_client.setex(
            key,
            settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
            new_hash
        )
        
        new_access = create_access_token({
            "sub": user_id,
            "role": user.role
        })

        return {
            "access_token": new_access,
            "refresh_token": new_refresh
        }

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

@router.post("/logout")
def logut_api(user=Depends(get_current_user)):
    redis_client.delete(f"refresh:{user.id}")
    return {"message": "Logged out"}

