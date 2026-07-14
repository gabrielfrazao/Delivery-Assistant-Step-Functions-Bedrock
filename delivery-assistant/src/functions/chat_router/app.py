"""
ChatRouter
Primeira etapa do prompt chaining do assistente de chat: usa um modelo
leve (Claude 3 Haiku) para classificar a intencao da pergunta do cliente
em uma unica palavra. O resultado deterministico alimenta um estado
Choice na Step Function, evitando gastar tokens do modelo "caro" em
perguntas que nao precisam de contexto do pedido.
"""
import json
import os
from typing import Any, Dict

import boto3

bedrock_runtime = boto3.client("bedrock-runtime")
MODEL_ID = os.environ.get("BEDROCK_ROUTER_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")

SYSTEM_PROMPT = (
    "Classifique a mensagem do cliente em uma unica categoria, respondendo "
    "APENAS com a palavra da categoria, sem pontuacao e sem explicacao: "
    "'order_status' (perguntas sobre onde esta o pedido, status, tempo de entrega) "
    "ou 'generic' (qualquer outro assunto, elogios, reclamacoes gerais, duvidas do cardapio)."
)


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    message = event["message"]

    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 10,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": [{"type": "text", "text": message}]}],
    }

    response = bedrock_runtime.invoke_model(
        modelId=MODEL_ID,
        body=json.dumps(body),
        contentType="application/json",
        accept="application/json",
    )

    payload = json.loads(response["body"].read())
    raw_intent = payload["content"][0]["text"].strip().lower()
    intent = raw_intent if raw_intent in ("order_status", "generic") else "generic"

    return {"name": intent}
