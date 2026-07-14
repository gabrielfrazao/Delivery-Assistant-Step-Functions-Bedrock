"""
NotifyCustomer
Publica a notificacao (mensagem gerada pelo Bedrock ou mensagem de erro)
em um topico SNS. Em producao, assinaturas desse topico poderiam entregar
a notificacao via push (SNS Platform Endpoint), SMS ou e-mail.
"""
import json
import os
from typing import Any, Dict

import boto3

sns = boto3.client("sns")
TOPIC_ARN = os.environ["NOTIFICATIONS_TOPIC_ARN"]


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    order_id = event["orderId"]
    customer_id = event.get("customerId")
    message = event.get("message", "")
    extra = event.get("extra")
    channel = event.get("channel", "push")

    full_message = message if not extra else f"{message} {extra}"

    sns.publish(
        TopicArn=TOPIC_ARN,
        Message=json.dumps(
            {
                "orderId": order_id,
                "customerId": customer_id,
                "channel": channel,
                "message": full_message,
            }
        ),
        Subject=f"Atualizacao do pedido {order_id}",
        MessageAttributes={
            "channel": {"DataType": "String", "StringValue": channel},
        },
    )

    return {"notified": True, "orderId": order_id}
