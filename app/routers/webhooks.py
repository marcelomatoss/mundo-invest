from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_db
from app.services import cliente_service

router = APIRouter(prefix="/webhooks/pipefy", tags=["webhooks"])


@router.post("/card-updated", response_model=schemas.WebhookResponse)
def card_updated(payload: schemas.WebhookPayload, db: Session = Depends(get_db)):
    cliente, mutation, variables, duplicado = cliente_service.processar_webhook(db, payload)

    if duplicado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Evento {payload.event_id} já processado",
        )

    if cliente is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cliente com e-mail {payload.cliente_email} não encontrado",
        )

    return schemas.WebhookResponse(
        status="ok",
        cliente=cliente,
        pipefy_mutation=mutation,
        pipefy_variables=variables,
    )
