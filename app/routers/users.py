from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select
from typing import List
from .. import models, database, auth

router = APIRouter(prefix="/users", tags=["users"])


def get_current_user(token: str = Query(...), db: Session = Depends(database.get_db)):
    payload = auth.decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    statement = select(models.User).where(models.User.id == payload["user_id"])
    user = db.exec(statement).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/me", response_model=models.UserResponse)
def get_current_user_info(current_user: models.User = Depends(get_current_user)):
    return current_user


@router.get("/", response_model=List[models.UserResponse])
def get_users(skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db)):
    statement = select(models.User).where(models.User.is_active == True).offset(skip).limit(limit)
    users = db.exec(statement).all()
    return users


@router.get("/{user_id}", response_model=models.UserResponse)
def get_user(user_id: int, db: Session = Depends(database.get_db)):
    statement = select(models.User).where(models.User.id == user_id)
    user = db.exec(statement).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/yggdrasil")
def update_yggdrasil_ip(
        yggdrasil_ip: str = Query(...),
        public_key: str = Query(None),
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user)
):
    current_user.yggdrasil_ip = yggdrasil_ip
    current_user.public_key = public_key
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return {"message": "Yggdrasil IP updated", "yggdrasil_ip": yggdrasil_ip}