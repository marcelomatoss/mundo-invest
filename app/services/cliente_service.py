from typing import Optional, Tuple
from sqlalchemy.orm import Session

from app import models, schemas
from app.services import pipefy_client


LIMITE_PATRIMONIO_ALTA_PRIORIDADE = 200_000


def criar_cliente(db: Session, payload: schemas.ClienteCreate) -> Tuple[models.Cliente, str, dict]:
    existente = db.query(models.Cliente).filter(models.Cliente.email == payload.cliente_email).first()
    if existente:
        raise ValueError("Cliente com este e-mail já cadastrado")

    cliente = models.Cliente(
        nome=payload.cliente_nome,
        email=payload.cliente_email,
        tipo_solicitacao=payload.tipo_solicitacao,
        valor_patrimonio=payload.valor_patrimonio,
        status="Aguardando Análise",
    )
    db.add(cliente)
    db.commit()
    db.refresh(cliente)

    mutation, variables = pipefy_client.build_create_card_payload(
        nome=cliente.nome,
        email=cliente.email,
        valor_patrimonio=cliente.valor_patrimonio,
        tipo_solicitacao=cliente.tipo_solicitacao,
    )
    pipefy_client.send_to_pipefy(mutation, variables)

    return cliente, mutation, variables


def calcular_prioridade(valor_patrimonio: float) -> str:
    if valor_patrimonio >= LIMITE_PATRIMONIO_ALTA_PRIORIDADE:
        return "prioridade_alta"
    return "prioridade_normal"


def processar_webhook(
    db: Session, payload: schemas.WebhookPayload
) -> Tuple[Optional[models.Cliente], Optional[str], Optional[dict], bool]:
    """Retorna (cliente, mutation, variables, duplicado)."""

    evento_existente = (
        db.query(models.WebhookEvent)
        .filter(models.WebhookEvent.event_id == payload.event_id)
        .first()
    )
    if evento_existente:
        return None, None, None, True

    cliente = (
        db.query(models.Cliente)
        .filter(models.Cliente.email == payload.cliente_email)
        .first()
    )
    if not cliente:
        return None, None, None, False

    prioridade = calcular_prioridade(cliente.valor_patrimonio)
    cliente.status = "Processado"
    cliente.prioridade = prioridade
    cliente.pipefy_card_id = payload.card_id

    evento = models.WebhookEvent(
        event_id=payload.event_id,
        card_id=payload.card_id,
        cliente_email=payload.cliente_email,
    )
    db.add(evento)
    db.commit()
    db.refresh(cliente)

    mutation, variables = pipefy_client.build_update_card_payload(
        card_id=payload.card_id,
        novo_status="Processado",
        prioridade=prioridade,
    )
    pipefy_client.send_to_pipefy(mutation, variables)

    return cliente, mutation, variables, False
