from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_db
from app.services import cliente_service

router = APIRouter(prefix="/clientes", tags=["clientes"])


@router.post("", response_model=schemas.ClienteCreateResponse, status_code=status.HTTP_201_CREATED)
def criar_cliente(payload: schemas.ClienteCreate, db: Session = Depends(get_db)):
    try:
        cliente, mutation, variables = cliente_service.criar_cliente(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))

    return schemas.ClienteCreateResponse(
        cliente=cliente,
        pipefy_mutation=mutation,
        pipefy_variables=variables,
    )
