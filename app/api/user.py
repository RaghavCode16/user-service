from fastapi import APIRouter, Depends, Query
from app.db.session import get_db
from app.services.user_service import list_users, search_user_by_email, delete_user
from sqlalchemy.orm import Session
from app.schemas.user import UserResponse
from app.core.security import require_user, require_admin

router = APIRouter(prefix="/user")


@router.get("/", response_model=list[UserResponse])
def get_users_api(
    page: int = Query(1, ge=1),
    limit: int = Query(10, le=100),
    db: Session = Depends(get_db),
    current_user = Depends(require_user)
):
    return list_users(db, page, limit)


@router.get("/search", response_model=list[UserResponse])
def search_users_api(
    email: str,
    db: Session = Depends(get_db),
    current_user = Depends(require_user)
):
    return search_user_by_email(db, email)

@router.delete("/{user_id}")
def delete_user_api(
    user_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):
    return delete_user(db, user_id)


@router.get("/me")
def get_my_profile(user=Depends(require_user)):
    return user