import json
from io import BytesIO


def _fake_bedrock_response(text: str):
    body = json.dumps({"content": [{"text": text}]}).encode("utf-8")
    return {"body": BytesIO(body)}


def test_classifica_pergunta_sobre_status(load_lambda, monkeypatch):
    app = load_lambda("chat_router")

    monkeypatch.setattr(
        app.bedrock_runtime,
        "invoke_model",
        lambda **kwargs: _fake_bedrock_response("order_status"),
    )

    result = app.handler({"message": "cade meu pedido?"}, None)

    assert result == {"name": "order_status"}


def test_classifica_pergunta_generica(load_lambda, monkeypatch):
    app = load_lambda("chat_router")

    monkeypatch.setattr(
        app.bedrock_runtime,
        "invoke_model",
        lambda **kwargs: _fake_bedrock_response("generic"),
    )

    result = app.handler({"message": "voces tem opcao vegana?"}, None)

    assert result == {"name": "generic"}


def test_resposta_fora_do_esperado_vira_generic(load_lambda, monkeypatch):
    app = load_lambda("chat_router")

    monkeypatch.setattr(
        app.bedrock_runtime,
        "invoke_model",
        lambda **kwargs: _fake_bedrock_response("nao sei"),
    )

    result = app.handler({"message": "oi"}, None)

    assert result == {"name": "generic"}
