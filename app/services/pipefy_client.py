"""
Camada de cliente do Pipefy.

As mutations GraphQL abaixo seguem rigorosamente a especificação da
documentação oficial do Pipefy (https://developers.pipefy.com/reference/),
mesmo que neste projeto nós não enviemos a requisição para o servidor real:
o objetivo é deixar o payload exato e pronto para ser disparado.

Mutations utilizadas:

1. createCard
   https://developers.pipefy.com/reference/createcard
   Recebe um CreateCardInput contendo `pipe_id` e `fields_attributes`
   (lista de pares `field_id`/`field_value`).

2. updateCardField
   https://developers.pipefy.com/reference/updatecardfield
   Recebe um UpdateCardFieldInput contendo `card_id`, `field_id` e
   `new_value`. Para alterar mais de um campo (status e prioridade),
   despachamos uma mutation por campo agrupada em um único documento
   GraphQL via aliases (`updateStatus`, `updatePrioridade`).
"""

from typing import Any, Dict, Tuple


# ID fictício do pipe de clientes no Pipefy. Em produção viria de configuração.
PIPE_ID = 123456789


CREATE_CARD_MUTATION = """
mutation CreateClienteCard($input: CreateCardInput!) {
  createCard(input: $input) {
    card {
      id
      title
      current_phase {
        id
        name
      }
      fields {
        name
        value
      }
    }
  }
}
""".strip()


UPDATE_CARD_FIELD_MUTATION = """
mutation UpdateClienteCardFields(
  $statusInput: UpdateCardFieldInput!
  $prioridadeInput: UpdateCardFieldInput!
) {
  updateStatus: updateCardField(input: $statusInput) {
    card {
      id
    }
    success
  }
  updatePrioridade: updateCardField(input: $prioridadeInput) {
    card {
      id
    }
    success
  }
}
""".strip()


def build_create_card_payload(
    nome: str, email: str, valor_patrimonio: float, tipo_solicitacao: str
) -> Tuple[str, Dict[str, Any]]:
    """Monta o payload `createCard` conforme CreateCardInput do Pipefy."""

    variables = {
        "input": {
            "pipe_id": PIPE_ID,
            "title": f"Cliente - {nome}",
            "fields_attributes": [
                {"field_id": "cliente_nome", "field_value": nome},
                {"field_id": "cliente_email", "field_value": email},
                {"field_id": "tipo_solicitacao", "field_value": tipo_solicitacao},
                {"field_id": "valor_patrimonio", "field_value": valor_patrimonio},
            ],
        }
    }
    return CREATE_CARD_MUTATION, variables


def build_update_card_payload(
    card_id: str, novo_status: str, prioridade: str
) -> Tuple[str, Dict[str, Any]]:
    """Monta o payload `updateCardField` para status + prioridade."""

    variables = {
        "statusInput": {
            "card_id": card_id,
            "field_id": "status",
            "new_value": novo_status,
        },
        "prioridadeInput": {
            "card_id": card_id,
            "field_id": "prioridade",
            "new_value": prioridade,
        },
    }
    return UPDATE_CARD_FIELD_MUTATION, variables


def send_to_pipefy(mutation: str, variables: Dict[str, Any]) -> Dict[str, Any]:
    """Simula o envio para o Pipefy. Em produção faria um POST para
    https://api.pipefy.com/graphql com header `Authorization: Bearer <token>`.
    """
    return {
        "simulated": True,
        "mutation": mutation,
        "variables": variables,
    }
