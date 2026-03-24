from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.user_service import register_user
from app.services.user_service import login_user
from app.core.security import get_current_user
from app.services.user_service import require_admin

router = APIRouter(prefix="/debug", tags=["debug"])

@router.post("/create-user")
def create_user_api(db: Session = Depends(get_db)):
    user = register_user(db, "user5@example.com", "121414")
    return {"id": user.id, "email": user.email}


@router.get("/me")
def get_me(current_user = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email
    }

@router.get("/admin/users")
def list_users(current_user = Depends(get_current_user)):
    require_admin(current_user)
    return {"message": "Only admin can see this"}