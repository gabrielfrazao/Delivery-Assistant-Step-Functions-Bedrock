"""
UpdateStatus
Atualiza o status do pedido na tabela DynamoDB. Essa tabela e a fonte
da verdade consultada pelo assistente de chat quando o cliente pergunta
"cadê meu pedido?".
"""
import os
import time
from typing import Any, Dict

import boto3

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["ORDERS_TABLE_NAME"])


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    order_id = event["orderId"]
    status = event["status"]

    table.update_item(
        Key={"orderId": order_id},
        UpdateExpression="SET #s = :status, updatedAt = :ts",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":status": status, ":ts": int(time.time())},
    )

    return {"orderId": order_id, "status": status}
