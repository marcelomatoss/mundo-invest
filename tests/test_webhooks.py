import pytest


def _criar_cliente(client, email: str, patrimonio: float):
    response = client.post(
        "/clientes",
        json={
            "cliente_nome": "Cliente Teste",
            "cliente_email": email,
            "tipo_solicitacao": "Atualização cadastral",
            "valor_patrimonio": patrimonio,
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.mark.parametrize(
    "patrimonio, prioridade_esperada",
    [
        (250_000, "prioridade_alta"),
        (200_000, "prioridade_alta"),
        (199_999, "prioridade_normal"),
        (50_000, "prioridade_normal"),
    ],
)
def test_webhook_aplica_regra_de_prioridade_por_patrimonio(
    client, db_session, patrimonio, prioridade_esperada
):
    email = f"cliente_{int(patrimonio)}@example.com"
    _criar_cliente(client, email=email, patrimonio=patrimonio)

    webhook_payload = {
        "event_id": f"evt_{int(patrimonio)}",
        "card_id": "card_456",
        "cliente_email": email,
        "timestamp": "2026-05-18T12:00:00Z",
    }
    response = client.post("/webhooks/pipefy/card-updated", json=webhook_payload)

    assert response.status_code == 200
    body = response.json()
    assert body["cliente"]["status"] == "Processado"
    assert body["cliente"]["prioridade"] == prioridade_esperada
    assert body["cliente"]["pipefy_card_id"] == "card_456"
    assert "updateCardField" in body["pipefy_mutation"]
    assert body["pipefy_variables"]["prioridadeInput"]["new_value"] == prioridade_esperada
    assert body["pipefy_variables"]["statusInput"]["new_value"] == "Processado"


def test_webhook_bloqueia_evento_duplicado(client):
    _criar_cliente(client, email="dup@example.com", patrimonio=300_000)

    webhook_payload = {
        "event_id": "evt_dup_123",
        "card_id": "card_dup",
        "cliente_email": "dup@example.com",
        "timestamp": "2026-05-18T12:00:00Z",
    }

    primeira = client.post("/webhooks/pipefy/card-updated", json=webhook_payload)
    assert primeira.status_code == 200

    segunda = client.post("/webhooks/pipefy/card-updated", json=webhook_payload)
    assert segunda.status_code == 409
    assert "já processado" in segunda.json()["detail"]


def test_webhook_cliente_inexistente_retorna_404(client):
    webhook_payload = {
        "event_id": "evt_nf",
        "card_id": "card_nf",
        "cliente_email": "nao-existe@example.com",
        "timestamp": "2026-05-18T12:00:00Z",
    }
    response = client.post("/webhooks/pipefy/card-updated", json=webhook_payload)
    assert response.status_code == 404
