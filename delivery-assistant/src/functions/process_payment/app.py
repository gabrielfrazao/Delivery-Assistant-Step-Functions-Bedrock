"""
ProcessPayment
Simula a integracao com um gateway de pagamento. Em um cenario real,
aqui entraria a chamada a API do provedor (Stripe, PagSeguro, Mercado
Pago, etc.). Lanca PaymentDeclinedError para o Step Functions capturar
via 'Catch' e seguir para o fluxo de falha.
"""
import random
from typing import Any, Dict


class PaymentDeclinedError(Exception):
    pass


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    order_id = event["orderId"]
    payment_method = event.get("paymentMethod", "credit_card")
    total = event.get("validation", {}).get("total", 0)

    approved = _charge(order_id, payment_method, total)

    if not approved:
        raise PaymentDeclinedError(f"Pagamento recusado para o pedido {order_id}")

    return {
        "status": "approved",
        "transactionId": f"txn_{order_id}",
        "amount": total,
        "method": payment_method,
    }


def _charge(order_id: str, method: str, amount: float) -> bool:
    # Simulacao: 90% de aprovacao. Troque por chamada real ao gateway.
    return random.random() < 0.9
