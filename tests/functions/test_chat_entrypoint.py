import json


def test_invoca_state_machine_e_retorna_200(load_lambda, monkeypatch):
    app = load_lambda("chat_entrypoint")

    def fake_start_sync_execution(stateMachineArn, input):
        assert stateMachineArn == app.STATE_MACHINE_ARN
        parsed = json.loads(input)
        assert parsed == {"orderId": "ORD-1", "message": "cade meu pedido?"}
        return {"status": "SUCCEEDED", "output": json.dumps({"orderId": "ORD-1", "answer": "A caminho!"})}

    monkeypatch.setattr(app.sfn, "start_sync_execution", fake_start_sync_execution)

    event = {"body": json.dumps({"orderId": "ORD-1", "message": "cade meu pedido?"})}

    response = app.handler(event, None)

    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"orderId": "ORD-1", "answer": "A caminho!"}


def test_retorna_502_quando_execucao_falha(load_lambda, monkeypatch):
    app = load_lambda("chat_entrypoint")

    monkeypatch.setattr(
        app.sfn,
        "start_sync_execution",
        lambda **kwargs: {"status": "FAILED", "error": "States.TaskFailed"},
    )

    event = {"body": json.dumps({"orderId": "ORD-1", "message": "oi"})}

    response = app.handler(event, None)

    assert response["statusCode"] == 502
