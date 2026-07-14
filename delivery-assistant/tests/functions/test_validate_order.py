def test_pedido_valido_retorna_isValid_true(load_lambda):
    app = load_lambda("validate_order")

    event = {
        "orderId": "ORD-1",
        "deliveryAddress": "Rua A, 1",
        "paymentMethod": "pix",
        "items": [{"name": "Pizza", "price": 10, "quantity": 2}],
    }

    result = app.handler(event, None)

    assert result["isValid"] is True
    assert result["reason"] is None
    assert result["total"] == 20


def test_pedido_sem_itens_e_invalido(load_lambda):
    app = load_lambda("validate_order")

    event = {"deliveryAddress": "Rua A, 1", "paymentMethod": "pix", "items": []}

    result = app.handler(event, None)

    assert result["isValid"] is False
    assert "item" in result["reason"].lower()


def test_pedido_sem_endereco_e_invalido(load_lambda):
    app = load_lambda("validate_order")

    event = {
        "paymentMethod": "pix",
        "items": [{"name": "Pizza", "price": 10, "quantity": 1}],
    }

    result = app.handler(event, None)

    assert result["isValid"] is False
    assert "endere" in result["reason"].lower()


def test_forma_pagamento_invalida(load_lambda):
    app = load_lambda("validate_order")

    event = {
        "deliveryAddress": "Rua A, 1",
        "paymentMethod": "boleto",
        "items": [{"name": "Pizza", "price": 10, "quantity": 1}],
    }

    result = app.handler(event, None)

    assert result["isValid"] is False
