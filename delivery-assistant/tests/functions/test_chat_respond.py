import json
from io import BytesIO


def _fake_bedrock_response(text: str):
    body = json.dumps({"content": [{"text": text}]}).encode("utf-8")
    return {"body": BytesIO(body)}


def test_responde_status_do_pedido_usando_dynamodb(load_lambda, monkeypatch):
    app = load_lambda("chat_respond")

    monkeypatch.setattr(
        app.table, "get_item", lambda Key: {"Item": {"orderId": Key["orderId"], "status": "OUT_FOR_DELIVERY"}}
    )

    captured = {}

    def fake_invoke_model(modelId, body, contentType, accept):
        captured["body"] = json.loads(body)
        return _fake_bedrock_response("Seu pedido esta a caminho!")

    monkeypatch.setattr(app.bedrock_runtime, "invoke_model", fake_invoke_model)

    event = {"mode": "order_status", "orderId": "ORD-1", "message": "cade meu pedido?"}

    result = app.handler(event, None)

    assert result == {"message": "Seu pedido esta a caminho!"}
    assert "a caminho do seu endereco" in captured["body"]["messages"][0]["content"][0]["text"]


def test_responde_pergunta_generica_sem_consultar_dynamodb(load_lambda, monkeypatch):
    app = load_lambda("chat_respond")

    def fail_get_item(**kwargs):
        raise AssertionError("Nao deveria consultar o DynamoDB para perguntas genericas")

    monkeypatch.setattr(app.table, "get_item", fail_get_item)
    monkeypatch.setattr(
        app.bedrock_runtime,
        "invoke_model",
        lambda **kwargs: _fake_bedrock_response("Sim, temos opcoes vegetarianas!"),
    )

    event = {"mode": "generic", "orderId": None, "message": "voces tem opcao vegetariana?"}

    result = app.handler(event, None)

    assert result == {"message": "Sim, temos opcoes vegetarianas!"}
