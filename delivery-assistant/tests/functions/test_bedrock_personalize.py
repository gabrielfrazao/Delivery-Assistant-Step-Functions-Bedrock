import json
from io import BytesIO

import pytest


def _fake_bedrock_response(text: str):
    body = json.dumps({"content": [{"text": text}]}).encode("utf-8")
    return {"body": BytesIO(body)}


def test_gera_mensagem_de_confirmacao(load_lambda, monkeypatch):
    app = load_lambda("bedrock_personalize")

    captured = {}

    def fake_invoke_model(modelId, body, contentType, accept):
        captured["modelId"] = modelId
        captured["body"] = json.loads(body)
        return _fake_bedrock_response("Pedido confirmado! Já vamos preparar tudo.")

    monkeypatch.setattr(app.bedrock_runtime, "invoke_model", fake_invoke_model)

    event = {
        "task": "order_confirmation",
        "orderId": "ORD-1",
        "customerName": "Marina",
        "items": [{"name": "Pizza"}],
    }

    result = app.handler(event, None)

    assert result["task"] == "order_confirmation"
    assert "confirmado" in result["message"].lower()
    assert captured["modelId"] == app.MODEL_ID
    assert "Marina" in captured["body"]["messages"][0]["content"][0]["text"]


def test_tarefa_desconhecida_lanca_erro(load_lambda):
    app = load_lambda("bedrock_personalize")

    with pytest.raises(ValueError):
        app.handler({"task": "inexistente"}, None)
