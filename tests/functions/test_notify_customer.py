import json


def test_publica_notificacao_no_sns(load_lambda, monkeypatch):
    app = load_lambda("notify_customer")

    captured = {}

    def fake_publish(**kwargs):
        captured.update(kwargs)
        return {"MessageId": "abc123"}

    monkeypatch.setattr(app.sns, "publish", fake_publish)

    event = {
        "orderId": "ORD-1",
        "customerId": "CUST-1",
        "message": "Seu pedido foi confirmado.",
        "extra": "Que tal uma sobremesa?",
        "channel": "push",
    }

    result = app.handler(event, None)

    assert result == {"notified": True, "orderId": "ORD-1"}
    assert captured["TopicArn"] == app.TOPIC_ARN
    body = json.loads(captured["Message"])
    assert body["message"] == "Seu pedido foi confirmado. Que tal uma sobremesa?"
    assert body["channel"] == "push"
