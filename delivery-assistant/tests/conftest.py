"""
Configuracao global do pytest.
Define as variaveis de ambiente que os modulos das Lambdas leem no
momento da importacao (nomes de tabela, ARNs, regiao), e expoe o
fixture 'load_lambda' para importar cada 'app.py' com um nome de
modulo unico -- todas as funcoes usam o mesmo nome de arquivo
(app.py), entao uma importacao ingenua faria a segunda sobrescrever
a primeira no cache do Python (sys.modules).
"""
import importlib.util
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("ORDERS_TABLE_NAME", "test-orders")
os.environ.setdefault(
    "NOTIFICATIONS_TOPIC_ARN", "arn:aws:sns:us-east-1:123456789012:test-notifications"
)
os.environ.setdefault("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
os.environ.setdefault("BEDROCK_ROUTER_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
os.environ.setdefault("BEDROCK_RESPOND_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0")
os.environ.setdefault(
    "CHAT_STATE_MACHINE_ARN",
    "arn:aws:states:us-east-1:123456789012:stateMachine:test-chat",
)

FUNCTIONS_DIR = Path(__file__).resolve().parent.parent / "src" / "functions"


@pytest.fixture
def load_lambda():
    """Retorna uma funcao que importa o app.py de uma Lambda pelo nome da pasta."""

    def _load(function_name: str):
        module_name = f"lambda_{function_name}"
        if module_name in sys.modules:
            return sys.modules[module_name]

        app_path = FUNCTIONS_DIR / function_name / "app.py"
        spec = importlib.util.spec_from_file_location(module_name, app_path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module

    return _load
