"""
ChatRespond
Segunda etapa do prompt chaining: gera a resposta final ao cliente.
Se o modo for 'order_status', busca o status real do pedido no DynamoDB
e injeta esse contexto no prompt (tecnica de RAG simplificada: contexto
estruturado de uma fonte de dados propria, nao busca semantica em texto
livre). Usa um modelo mais robusto (Claude 3 Sonnet) para a resposta
final ao cliente, aproveitando melhor qualidade de escrita.
"""
import json
import os
from typing import Any, Dict

import boto3

bedrock_runtime = boto3.client("bedrock-runtime")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["ORDERS_TABLE_NAME"])

MODEL_ID = os.environ.get("BEDROCK_RESPOND_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0")

STATUS_LABELS = {
    "CONFIRMED": "confirmado e sendo preparado em breve",
    "PREPARING": "em preparo na cozinha",
    "OUT_FOR_DELIVERY": "a caminho do seu endereco",
    "DELIVERED": "entregue",
}


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    mode = event["mode"]
    order_id = event.get("orderId")
    message = event["message"]

    if mode == "order_status":
        status = _fetch_status(order_id)
        system_prompt = (
            "Voce e o assistente de delivery. Responda a pergunta do cliente sobre o "
            "status do pedido de forma curta, simpatica e clara, em portugues do Brasil, "
            "usando apenas a informacao de status fornecida no contexto."
        )
        user_prompt = (
            f"Status atual do pedido {order_id}: {STATUS_LABELS.get(status, status)}.\n"
            f"Pergunta do cliente: {message}"
        )
    else:
        system_prompt = (
            "Voce e o assistente de delivery de um aplicativo de comida. Responda a "
            "mensagem do cliente de forma educada, curta e util, em portugues do Brasil. "
            "Se nao souber a resposta, oriente o cliente a falar com o suporte humano."
        )
        user_prompt = message

    answer = _invoke_bedrock(system_prompt, user_prompt)
    return {"message": answer}


def _fetch_status(order_id: str) -> str:
    if not order_id:
        return "desconhecido"
    item = table.get_item(Key={"orderId": order_id}).get("Item")
    return item["status"] if item else "nao_encontrado"


def _invoke_bedrock(system_prompt: str, user_prompt: str) -> str:
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 200,
        "system": system_prompt,
        "messages": [{"role": "user", "content": [{"type": "text", "text": user_prompt}]}],
    }

    response = bedrock_runtime.invoke_model(
        modelId=MODEL_ID,
        body=json.dumps(body),
        contentType="application/json",
        accept="application/json",
    )

    payload = json.loads(response["body"].read())
    return payload["content"][0]["text"].strip()
