# Mundo Invest — Client Management & Pipefy Integration

API interna para gerenciar clientes e patrimônios investidos, com mapeamento das ações para o Pipefy via GraphQL. A persistência é local (SQLite por padrão), mas o **formato exato das mutations GraphQL segue a documentação oficial do Pipefy** (`createCard` e `updateCardField`).

Stack: **Python 3.11+, FastAPI, SQLAlchemy, Pydantic, Pytest**.

---

## Estrutura de pastas

```
mundo-invest/
├── app/
│   ├── main.py                  # Boot da aplicação FastAPI
│   ├── database.py              # Engine, sessão e init do SQLAlchemy
│   ├── models.py                # Tabelas: Cliente, WebhookEvent
│   ├── schemas.py               # Schemas Pydantic (entrada/saída)
│   ├── routers/
│   │   ├── clientes.py          # POST /clientes
│   │   └── webhooks.py          # POST /webhooks/pipefy/card-updated
│   └── services/
│       ├── cliente_service.py   # Regras de negócio (validação, prioridade, idempotência)
│       └── pipefy_client.py     # Mutations GraphQL do Pipefy (createCard / updateCardField)
├── tests/
│   ├── conftest.py              # Fixtures (DB em memória + TestClient)
│   ├── test_clientes.py
│   └── test_webhooks.py
├── requirements.txt
├── pytest.ini
└── README.md
```

A separação em **routers / services / models** isola a regra de negócio (services) das camadas HTTP (routers) e de persistência (models). O `pipefy_client` é uma camada anti-corrupção: o resto do sistema não conhece o formato GraphQL do Pipefy.

---

## Execução local

### 1. Pré-requisitos
- Python 3.11+
- `pip`

### 2. Instalar dependências
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Subir a API
```bash
uvicorn app.main:app --reload
```

A API sobe em `http://localhost:8000`. Docs interativos em `http://localhost:8000/docs`.
O banco SQLite `mundo_invest.db` é criado automaticamente no primeiro startup.

### 4. Rodar os testes
```bash
pytest
```

Os testes usam um banco SQLite **em memória** isolado por fixture — não tocam no banco local.

---

## Endpoints e exemplos `curl`

### POST `/clientes` — criar cliente

```bash
curl -X POST http://localhost:8000/clientes \
  -H "Content-Type: application/json" \
  -d '{
    "cliente_nome": "João Silva",
    "cliente_email": "joao.silva@example.com",
    "tipo_solicitacao": "Atualização cadastral",
    "valor_patrimonio": 250000
  }'
```

**Resposta (201):**
```json
{
  "cliente": {
    "id": 1,
    "nome": "João Silva",
    "email": "joao.silva@example.com",
    "tipo_solicitacao": "Atualização cadastral",
    "valor_patrimonio": 250000.0,
    "status": "Aguardando Análise",
    "prioridade": null,
    "pipefy_card_id": null,
    "created_at": "2026-05-22T12:00:00",
    "updated_at": "2026-05-22T12:00:00"
  },
  "pipefy_mutation": "mutation CreateClienteCard($input: CreateCardInput!) { createCard(input: $input) { card { id title ... } } }",
  "pipefy_variables": {
    "input": {
      "pipe_id": 123456789,
      "title": "Cliente - João Silva",
      "fields_attributes": [
        {"field_id": "cliente_nome", "field_value": "João Silva"},
        {"field_id": "cliente_email", "field_value": "joao.silva@example.com"},
        {"field_id": "tipo_solicitacao", "field_value": "Atualização cadastral"},
        {"field_id": "valor_patrimonio", "field_value": 250000.0}
      ]
    }
  }
}
```

### POST `/webhooks/pipefy/card-updated` — webhook do Pipefy

```bash
curl -X POST http://localhost:8000/webhooks/pipefy/card-updated \
  -H "Content-Type: application/json" \
  -d '{
    "event_id": "evt_123",
    "card_id": "card_456",
    "cliente_email": "joao.silva@example.com",
    "timestamp": "2026-05-18T12:00:00Z"
  }'
```

**Resposta (200):** cliente com `status = "Processado"` e `prioridade` calculada (`prioridade_alta` se `valor_patrimonio >= 200000`, caso contrário `prioridade_normal`), e a mutation `updateCardField` montada.

Repetir o mesmo `event_id` retorna **409 Conflict** (idempotência).

---

## Mutations GraphQL do Pipefy

As mutations vivem em [`app/services/pipefy_client.py`](app/services/pipefy_client.py) e seguem a [documentação oficial do Pipefy](https://developers.pipefy.com/reference/):

- **[`createCard`](https://developers.pipefy.com/reference/createcard)** — recebe `CreateCardInput` com `pipe_id`, `title` e `fields_attributes` (lista de `field_id`/`field_value`).
- **[`updateCardField`](https://developers.pipefy.com/reference/updatecardfield)** — recebe `UpdateCardFieldInput` com `card_id`, `field_id` e `new_value`. Para atualizar status **e** prioridade no mesmo round-trip usamos **aliases GraphQL** (`updateStatus` e `updatePrioridade`).

A função `send_to_pipefy(...)` está como stub — em produção bastaria fazer `POST https://api.pipefy.com/graphql` com `Authorization: Bearer <PIPEFY_TOKEN>`.

---

## Regras de negócio

| Cenário | Comportamento |
|--------|---------------|
| `POST /clientes` válido | Cliente salvo com `status = "Aguardando Análise"`; mutation `createCard` montada. |
| E-mail inválido ou campo faltando | `422 Unprocessable Entity` (validação Pydantic). |
| E-mail duplicado | `409 Conflict`. |
| Webhook com `valor_patrimonio >= 200_000` | `prioridade_alta`. |
| Webhook com `valor_patrimonio < 200_000` | `prioridade_normal`. |
| Webhook com `event_id` já processado | `409 Conflict` (idempotência via tabela `webhook_events`). |
| Webhook para cliente inexistente | `404 Not Found`. |

---

## Testes (obrigatórios)

Cobertos em `tests/`:

1. **Criação de cliente** com payload válido + persistência no banco — `test_clientes.py::test_criar_cliente_com_payload_valido_salva_no_banco`.
2. **Regra de prioridade** do webhook por faixa de patrimônio (200k inclusivo) — `test_webhooks.py::test_webhook_aplica_regra_de_prioridade_por_patrimonio` (parametrizado).
3. **Bloqueio de evento duplicado** por `event_id` — `test_webhooks.py::test_webhook_bloqueia_evento_duplicado`.

Extras: validação de e-mail/campos obrigatórios e webhook para cliente inexistente.

```bash
pytest
```

---

## Visão de Produção (AWS)

A arquitetura abaixo escala o que está implementado aqui mantendo o mesmo contrato:

- **API Gateway (HTTP API)** expõe `POST /clientes` e `POST /webhooks/pipefy/card-updated`. Faz throttling, autenticação e validação básica de schema antes de invocar o backend.
- **AWS Lambda** roda os handlers (mesmo código FastAPI via Mangum, ou handlers individuais). Cada endpoint vira uma função independente, com IAM role separado e escalando sob demanda.
- **Persistência**:
  - **DynamoDB** é a escolha natural para um fluxo de eventos: uma tabela `Clientes` com `email` como PK e GSI por `pipefy_card_id`; uma tabela `WebhookEvents` com `event_id` como PK e TTL para limpeza automática. O GSI + condição `attribute_not_exists(event_id)` no `PutItem` garante idempotência sem race conditions.
  - Alternativa relacional: **RDS PostgreSQL** com **RDS Proxy** (essencial para Lambda, que abriria milhares de conexões diretas).
- **Webhook robusto**: API Gateway → Lambda apenas valida e publica em uma fila **SQS** (FIFO com `MessageDeduplicationId = event_id`). Um worker Lambda consome a fila, faz a atualização no banco e a chamada `updateCardField` no Pipefy. Isso dá retry automático, *dead-letter queue* para falhas e desacopla picos de webhook do tempo de resposta.
- **Segredos** (token do Pipefy) ficam no **AWS Secrets Manager** / **Parameter Store**, montados via env var na Lambda.
- **Observabilidade**: **CloudWatch Logs** + métricas customizadas (eventos duplicados, latência da chamada Pipefy), alarmes em DLQ não vazia. **X-Ray** para tracing ponta-a-ponta entre API Gateway, Lambda, SQS e Pipefy.
- **Deploy**: SAM ou Terraform versionando API Gateway, Lambdas, SQS, DynamoDB e IAM. CI no GitHub Actions roda `pytest` e empacota o deploy.

Para volumes muito altos de webhooks, o desacoplamento via SQS é o ponto mais importante: garante que um pico no Pipefy não derrube a API e que cada evento seja processado **exatamente uma vez** mesmo com retries.
