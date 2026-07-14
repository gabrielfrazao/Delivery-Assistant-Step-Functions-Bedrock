"""
ValidateOrder
Valida o payload do pedido recebido pela state machine: itens, endereco
de entrega e forma de pagamento informada. Nao lanca excecao para pedido
invalido -- retorna isValid=false e um motivo, para a Step Function
decidir o proximo passo via estado Choice.
"""
from typing import Any, Dict


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    items = event.get("items") or []
    address = event.get("deliveryAddress")
    payment_method = event.get("paymentMethod")

    if not items:
        return _invalid("O pedido precisa ter ao menos um item.")

    if not address:
        return _invalid("Endereco de entrega nao informado.")

    if payment_method not in ("credit_card", "debit_card", "pix"):
        return _invalid("Forma de pagamento invalida ou nao informada.")

    total = sum(item.get("price", 0) * item.get("quantity", 1) for item in items)
    if total <= 0:
        return _invalid("Valor total do pedido invalido.")

    return {
        "isValid": True,
        "reason": None,
        "total": total,
    }


def _invalid(reason: str) -> Dict[str, Any]:
    return {"isValid": False, "reason": reason, "total": 0}
