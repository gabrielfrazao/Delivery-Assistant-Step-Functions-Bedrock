import pytest


def test_pagamento_aprovado(load_lambda, monkeypatch):
    app = load_lambda("process_payment")
    monkeypatch.setattr(app.random, "random", lambda: 0.1)  # < 0.9 => aprovado

    event = {
        "orderId": "ORD-1",
        "paymentMethod": "credit_card",
        "validation": {"total": 42.0},
    }

    result = app.handler(event, None)

    assert result["status"] == "approved"
    assert result["amount"] == 42.0
    assert result["transactionId"] == "txn_ORD-1"


def test_pagamento_recusado_lanca_excecao(load_lambda, monkeypatch):
    app = load_lambda("process_payment")
    monkeypatch.setattr(app.random, "random", lambda: 0.99)  # >= 0.9 => recusado

    event = {
        "orderId": "ORD-2",
        "paymentMethod": "pix",
        "validation": {"total": 15.0},
    }

    with pytest.raises(app.PaymentDeclinedError):
        app.handler(event, None)
