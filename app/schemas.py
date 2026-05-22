from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class ClienteCreate(BaseModel):
    cliente_nome: str = Field(..., min_length=1)
    cliente_email: EmailStr
    tipo_solicitacao: str = Field(..., min_length=1)
    valor_patrimonio: float = Field(..., ge=0)


class ClienteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: str
    tipo_solicitacao: str
    valor_patrimonio: float
    status: str
    prioridade: Optional[str] = None
    pipefy_card_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ClienteCreateResponse(BaseModel):
    cliente: ClienteOut
    pipefy_mutation: str
    pipefy_variables: dict


class WebhookPayload(BaseModel):
    event_id: str = Field(..., min_length=1)
    card_id: str = Field(..., min_length=1)
    cliente_email: EmailStr
    timestamp: datetime


class WebhookResponse(BaseModel):
    status: str
    cliente: ClienteOut
    pipefy_mutation: str
    pipefy_variables: dict
