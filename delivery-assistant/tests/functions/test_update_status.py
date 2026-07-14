def test_atualiza_status_no_dynamodb(load_lambda, monkeypatch):
    app = load_lambda("update_status")

    captured = {}

    def fake_update_item(**kwargs):
        captured.update(kwargs)
        return {}

    monkeypatch.setattr(app.table, "update_item", fake_update_item)

    event = {"orderId": "ORD-1", "status": "PREPARING"}

    result = app.handler(event, None)

    assert result == {"orderId": "ORD-1", "status": "PREPARING"}
    assert captured["Key"] == {"orderId": "ORD-1"}
    assert captured["ExpressionAttributeValues"][":status"] == "PREPARING"
