"""
ChatEntrypoint
Funcao exposta via Lambda Function URL (mesmo padrao do post da AWS:
Lambda como porta de entrada do cliente, que aciona uma Express
Workflow sincrona do Step Functions). Recebe a pergunta do cliente,
inicia a execucao sincrona 'ChatAssistantStateMachine' e retorna a
resposta gerada pelo Bedrock.
"""
import json
import os
from typing import Any, Dict

import boto3

sfn = boto3.client("stepfunctions")
STATE_MACHINE_ARN = os.environ["CHAT_STATE_MACHINE_ARN"]


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    body = _parse_body(event)

    execution_input = {
        "orderId": body.get("orderId"),
        "message": body.get("message", ""),
    }

    result = sfn.start_sync_execution(
        stateMachineArn=STATE_MACHINE_ARN,
        input=json.dumps(execution_input),
    )

    if result["status"] != "SUCCEEDED":
        return _response(502, {"error": "Falha ao processar a mensagem.", "detail": result.get("error")})

    output = json.loads(result["output"])
    return _response(200, output)


def _parse_body(event: Dict[str, Any]) -> Dict[str, Any]:
    raw_body = event.get("body", "{}") or "{}"
    if event.get("isBase64Encoded"):
        import base64

        raw_body = base64.b64decode(raw_body).decode("utf-8")
    return json.loads(raw_body)


def _response(status_code: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload, ensure_ascii=False),
    }
