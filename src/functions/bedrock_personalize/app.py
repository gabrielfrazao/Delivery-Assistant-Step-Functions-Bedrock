"""
BedrockPersonalize
Cada tarefa do Step Functions que precisa de texto gerado por IA chama
esta funcao com um 'task' especifico (prompt chaining): cada subtarefa
tem um prompt curto e focado, em vez de um unico prompt gigante que
tenta fazer tudo. Isso reduz tokens de saida, custo e latencia -- e
facilita testar/trocar modelos por tarefa.

Modelo padrao: Anthropic Claude 3 Haiku (rapido e barato) para mensagens
curtas. Pode ser trocado por Claude 3 Sonnet via variavel de ambiente
quando a qualidade da resposta for mais critica que a latencia.
"""
import json
import os
from typing import Any, Dict

import boto3

bedrock_runtime = boto3.client("bedrock-runtime")

MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")

SYSTEM_PROMPTS = {
    "order_confirmation": (
        "Voce e o assistente de delivery de um aplicativo de comida. Escreva uma "
        "mensagem curta (ate 2 frases), calorosa e informal em portugues do Brasil, "
        "confirmando que o pedido foi recebido e o pagamento aprovado. Nao inclua "
        "saudacoes genericas como 'Ola', va direto ao ponto."
    ),
    "upsell_suggestion": (
        "Voce e um assistente de delivery. Com base nos itens do pedido, sugira em "
        "uma unica frase curta um complemento (bebida, sobremesa ou acompanhamento) "
        "que combine bem, em tom leve e nao insistente. Responda em portugues do Brasil."
    ),
    "delivery_eta": (
        "Voce e o assistente de delivery. Escreva uma mensagem curta (1-2 frases) "
        "avisando que o pedido saiu para entrega, em tom animado, em portugues do Brasil."
    ),
    "thank_you": (
        "Voce e o assistente de delivery. Escreva uma mensagem curta de agradecimento "
        "pela confianca, desejando bom apetite, em portugues do Brasil."
    ),
}


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    task = event["task"]
    system_prompt = SYSTEM_PROMPTS.get(task)
    if not system_prompt:
        raise ValueError(f"Tarefa de personalizacao desconhecida: {task}")

    user_prompt = _build_user_prompt(task, event)
    message = _invoke_bedrock(system_prompt, user_prompt)

    return {"task": task, "message": message}


def _build_user_prompt(task: str, event: Dict[str, Any]) -> str:
    if task == "order_confirmation":
        items = event.get("items", [])
        names = ", ".join(i.get("name", "item") for i in items)
        return f"Cliente: {event.get('customerName', 'cliente')}. Itens do pedido: {names}."

    if task == "upsell_suggestion":
        items = event.get("items", [])
        names = ", ".join(i.get("name", "item") for i in items)
        return f"Itens do pedido atual: {names}."

    if task == "delivery_eta":
        return f"Cliente: {event.get('customerName', 'cliente')}."

    if task == "thank_you":
        return f"Cliente: {event.get('customerName', 'cliente')}."

    return json.dumps(event, ensure_ascii=False)


def _invoke_bedrock(system_prompt: str, user_prompt: str) -> str:
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 150,
        "system": system_prompt,
        "messages": [
            {"role": "user", "content": [{"type": "text", "text": user_prompt}]}
        ],
    }

    response = bedrock_runtime.invoke_model(
        modelId=MODEL_ID,
        body=json.dumps(body),
        contentType="application/json",
        accept="application/json",
    )

    payload = json.loads(response["body"].read())
    return payload["content"][0]["text"].strip()
