from app import models


def test_criar_cliente_com_payload_valido_salva_no_banco(client, db_session):
    session, _ = db_session
    payload = {
        "cliente_nome": "João Silva",
        "cliente_email": "joao.silva@example.com",
        "tipo_solicitacao": "Atualização cadastral",
        "valor_patrimonio": 250000,
    }

    response = client.post("/clientes", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["cliente"]["nome"] == "João Silva"
    assert body["cliente"]["email"] == "joao.silva@example.com"
    assert body["cliente"]["status"] == "Aguardando Análise"
    assert body["cliente"]["valor_patrimonio"] == 250000

    assert "createCard" in body["pipefy_mutation"]
    assert body["pipefy_variables"]["input"]["fields_attributes"]

    cliente_no_banco = session.query(models.Cliente).filter_by(email="joao.silva@example.com").first()
    assert cliente_no_banco is not None
    assert cliente_no_banco.status == "Aguardando Análise"
    assert cliente_no_banco.valor_patrimonio == 250000


def test_criar_cliente_email_invalido_retorna_422(client):
    payload = {
        "cliente_nome": "Maria",
        "cliente_email": "email-invalido",
        "tipo_solicitacao": "Atualização cadastral",
        "valor_patrimonio": 1000,
    }
    response = client.post("/clientes", json=payload)
    assert response.status_code == 422


def test_criar_cliente_campos_obrigatorios_ausentes_retorna_422(client):
    response = client.post("/clientes", json={"cliente_nome": "Maria"})
    assert response.status_code == 422
