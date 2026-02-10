from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post("", response_model=schemas.ConversationOut)
def create_conversation(
    payload: schemas.ConversationCreate, db: Session = Depends(get_db)
):
    return crud.create_conversation(
        db,
        payload.business_id,
        payload.title,
        payload.type,
        payload.meta
    )


@router.get("", response_model=List[schemas.ConversationOut])
def list_conversations(
    business_id: str, skip: int = 0, limit: int = 20, db: Session = Depends(get_db)
):
    return crud.get_conversations(db, business_id, skip, limit)


@router.get("/{conversation_id}", response_model=schemas.ConversationOut)
def get_conversation(conversation_id: str, db: Session = Depends(get_db)):
    conversation = crud.get_conversation(db, conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    return conversation


@router.get("/{conversation_id}/messages", response_model=List[schemas.MessageOut])
def get_messages(conversation_id: str, db: Session = Depends(get_db)):
    conversation = crud.get_conversation(db, conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    
    return crud.get_conversation_messages(db, conversation_id)
