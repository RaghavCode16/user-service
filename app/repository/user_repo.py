from sqlalchemy.orm import Session
from app.models.user import User


def create_user(db: Session, email: str, password: str):
    user = User(email=email, password=password)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_users(db: Session, skip: int = 0, limit: int = 10):
    return (
        db.query(User)
        .filter(User.is_active == True)  
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_user_by_email(db: Session, email: str):
    return (
        db.query(User)
        .filter(
            User.email == email,
            User.is_active == True        
        )
        .first()
    )


def get_user_by_id(db: Session, user_id: int):
    return (
        db.query(User)
        .filter(
            User.id == user_id,
            User.is_active == True
        )
        .first()
    )


def search_users(db: Session, email: str):
    return (
        db.query(User)
        .filter(
            User.email.ilike(f"%{email}%"),
            User.is_active == True 
        )
        .all()
    )


def deactivate_user(db: Session, user_id: int):
    user = db.query(User).filter(User.id == user_id).first()

    if user:
        user.is_active = False
        db.commit()
        db.refresh(user)

    return user