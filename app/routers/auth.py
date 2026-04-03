from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from .. import models, auth, database

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=models.UserResponse)
def register(user_data: models.UserCreate, db: Session = Depends(database.get_db)):
    # Проверка существования пользователя
    statement = select(models.User).where(
        (models.User.username == user_data.username) |
        (models.User.email == user_data.email)
    )
    existing_user = db.exec(statement).first()

    if existing_user:
        raise HTTPException(status_code=400, detail="Username or email already registered")

    # Создание пользователя
    db_user = models.User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=auth.get_password_hash(user_data.password)
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@router.post("/login", response_model=models.Token)
def login(user_data: models.UserCreate, db: Session = Depends(database.get_db)):
    statement = select(models.User).where(models.User.username == user_data.username)
    db_user = db.exec(statement).first()

    if not db_user or not auth.verify_password(user_data.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = auth.create_access_token({"sub": db_user.username, "user_id": db_user.id})
    return {"access_token": token, "token_type": "bearer"}