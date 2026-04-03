# app/routers/messages.py

from fastapi import APIRouter, Depends, HTTPException, WebSocket, Query, BackgroundTasks
from sqlmodel import Session, select
from .. import models, database, auth
from ..websocket_manager import manager
from typing import List

router = APIRouter(prefix="/messages", tags=["messages"])


def get_current_user(token: str = Query(...), db: Session = Depends(database.get_db)):
    payload = auth.decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    statement = select(models.User).where(models.User.id == payload["user_id"])
    user = db.exec(statement).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def _send_ws_notification(user_id: int, message: dict):
    """Отправка уведомления через WebSocket (в фоне)"""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.create_task(manager.send_personal_message(message, user_id))
    except RuntimeError:

        pass
    except Exception:
        pass

@router.post("/", response_model=models.MessageResponse)
def send_message(
        msg_data: models.MessageCreate,
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user),
):

    statement = select(models.User).where(models.User.id == msg_data.receiver_id)
    receiver = db.exec(statement).first()

    if not receiver:
        raise HTTPException(status_code=404, detail="Receiver not found")

    # Создание сообщения
    db_msg = models.Message(
        content=msg_data.content,
        sender_id=current_user.id,
        receiver_id=receiver.id
    )
    db.add(db_msg)
    db.commit()
    db.refresh(db_msg)


    notification = {
        "type": "new_message",
        "message": models.MessageResponse.model_validate(db_msg).model_dump()
    }


    _send_ws_notification(receiver.id, notification)



    return db_msg


@router.get("/history/{receiver_id}", response_model=List[models.MessageResponse])
def get_history(
        receiver_id: int,
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user)
):
    statement = select(models.Message).where(
        ((models.Message.sender_id == current_user.id) & (models.Message.receiver_id == receiver_id)) |
        ((models.Message.sender_id == receiver_id) & (models.Message.receiver_id == current_user.id))
    ).order_by(models.Message.timestamp)

    messages = db.exec(statement).all()
    return messages


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    payload = auth.decode_token(token)
    if not payload:
        await websocket.close()
        return

    user_id = payload["user_id"]
    await manager.connect(user_id, websocket)

    try:
        while True:
            data = await websocket.receive_json()

    except Exception:
        manager.disconnect(user_id)