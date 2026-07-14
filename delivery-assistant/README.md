# 🛵 Delivery Assistant — AWS Step Functions + Amazon Bedrock

Assistente de delivery serverless que orquestra todo o ciclo de vida de um pedido — recepção, validação, pagamento, preparo e entrega — usando **AWS Step Functions**, e que usa **Amazon Bedrock** para personalizar mensagens ao cliente e responder perguntas em linguagem natural sobre o pedido.

Projeto construído como desafio prático de portfólio, inspirado em:
- [AWS Step Functions](https://aws.amazon.com/pt/step-functions/)
- [AWS Step Functions Examples](https://github.com/aws-samples/aws-stepfunctions-examples)
- [Assistente virtual de baixa latência com Serverless e Bedrock (AWS Blog Brasil)](https://aws.amazon.com/pt/blogs/aws-brasil/como-criar-um-assistente-virtual-de-baixa-latencia-com-multiplos-modelos-usando-serverless-e-amazon-bedrock/)

---

## 🎯 Objetivo

Automatizar e orquestrar o fluxo completo de pedidos de um app de delivery, mantendo o cliente informado com mensagens **geradas por IA generativa** (tom simpático, contexto do pedido, sugestões de upsell) em vez de textos estáticos, e oferecer um **assistente de chat** que responde "cadê meu pedido?" usando o status real armazenado no DynamoDB.

## 🏗️ Arquitetura

![Arquitetura](diagrams/architecture.svg)

O projeto tem **duas máquinas de estado** (Step Functions) e um pequeno conjunto de funções Lambda, seguindo o padrão *Prompt Chaining* descrito no blog da AWS: cada tarefa do Step Functions faz uma invocação pequena e focada ao Bedrock, em vez de um único prompt gigante.

### 1) `OrderProcessingStateMachine` (Standard Workflow)

Orquestra o pedido do início ao fim. Roda como Standard Workflow porque o processo é longo (minutos/horas até a entrega) e precisa de estados de espera (`Wait`), o que não é adequado a um Express Workflow.

```
Início
  │
  ▼
ValidateOrder (Lambda) ──► Choice: pedido válido?
  │ não                         │ sim
  ▼                              ▼
NotifyInvalidOrder          ProcessPayment (Lambda)
  │                              │
  ▼                        Choice: pagamento aprovado?
  Fail                     │ não            │ sim
                            ▼                 ▼
                     NotifyPaymentFailed   Parallel
                            │                 ├─ GeneratePersonalizedMessage (Bedrock)
                            ▼                 └─ GenerateUpsellSuggestion (Bedrock)
                           Fail                    │
                                                    ▼
                                          UpdateOrderStatus=CONFIRMED (DynamoDB)
                                                    ▼
                                          NotifyCustomer (SNS)
                                                    ▼
                                          Wait (preparo)
                                                    ▼
                                          UpdateOrderStatus=PREPARING
                                                    ▼
                                          Wait (deslocamento)
                                                    ▼
                                          UpdateOrderStatus=OUT_FOR_DELIVERY
                                                    ▼
                                          GenerateDeliveryETAMessage (Bedrock)
                                                    ▼
                                          NotifyCustomer (SNS)
                                                    ▼
                                          Wait (entrega)
                                                    ▼
                                          UpdateOrderStatus=DELIVERED
                                                    ▼
                                          GenerateThankYouMessage (Bedrock)
                                                    ▼
                                          NotifyCustomer (SNS)
                                                    ▼
                                                 Succeed
```

Definição completa: [`statemachine/order_processing.asl.json`](statemachine/order_processing.asl.json)

### 2) `ChatAssistantStateMachine` (Express Sync Workflow)

Implementa o mesmo padrão do assistente de baixa latência do blog da AWS: uma Lambda com Function URL recebe a pergunta do cliente, invoca essa máquina de estado síncrona, que decide (roteamento por LLM leve) se a pergunta é sobre status do pedido, e então gera a resposta final com um modelo mais robusto.

```
Início
  │
  ▼
ClassifyIntent (Bedrock — modelo leve, ex: Haiku)
  │
  ▼
Choice: intenção == "order_status"?
  │ sim                              │ não
  ▼                                   ▼
FetchOrderStatus (DynamoDB)     GenerateGenericAnswer (Bedrock)
  │                                   │
  ▼                                   │
GenerateStatusAnswer (Bedrock) ◄──────┘
  │
  ▼
Fim (retorna resposta ao Lambda/cliente)
```

Definição completa: [`statemachine/chat_assistant.asl.json`](statemachine/chat_assistant.asl.json)

## 📁 Estrutura do repositório

```
delivery-assistant/
├── README.md
├── template.yaml                     # AWS SAM — infraestrutura como código
├── pytest.ini
├── requirements-dev.txt
├── .github/workflows/
│   ├── ci.yml                        # Testes + validação do template em todo push/PR
│   └── deploy.yml                    # Deploy automático na branch main (via OIDC)
├── statemachine/
│   ├── order_processing.asl.json     # Máquina de estado do ciclo do pedido
│   └── chat_assistant.asl.json       # Máquina de estado do chat com IA
├── src/functions/
│   ├── validate_order/               # Valida payload, itens, endereço
│   ├── process_payment/              # Simula gateway de pagamento
│   ├── bedrock_personalize/          # Chama o Bedrock (mensagens, upsell, ETA)
│   ├── update_status/                # Atualiza status no DynamoDB
│   ├── notify_customer/              # Publica notificação via SNS
│   ├── chat_router/                  # Classifica intenção da pergunta (Bedrock)
│   ├── chat_respond/                 # Gera resposta final (Bedrock + DynamoDB)
│   └── chat_entrypoint/              # Lambda com Function URL que aciona o chat
├── tests/functions/                  # Testes unitários (pytest) de cada Lambda
├── events/                           # Payloads de exemplo para testar local/console
├── docs/ARCHITECTURE.md              # Detalhamento técnico e decisões
└── diagrams/architecture.svg
```

## ⚙️ Pré-requisitos

- Conta AWS com acesso liberado aos modelos usados no [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html) (ex.: Anthropic Claude 3 Haiku e Sonnet)
- [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/what-is-sam.html) instalado
- [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) configurado (`aws configure`)
- Python 3.12

## 🚀 Deploy

```bash
git clone https://github.com/<seu-usuario>/delivery-assistant.git
cd delivery-assistant
sam build
sam deploy --guided
```

Durante o `--guided`, informe:
- **Stack Name**: `delivery-assistant`
- **AWS Region**: uma região com suporte a Bedrock (ex.: `us-east-1`)
- **Confirm changes before deploy**: `Y`
- **Allow SAM CLI IAM role creation**: `Y`

Ao final, o SAM exibe os outputs `OrderProcessingStateMachineArn` e `ChatAssistantFunctionUrl`.

## 🧪 Testando

Disparar um pedido de teste (Standard Workflow, assíncrono):

```bash
aws stepfunctions start-execution \
  --state-machine-arn <OrderProcessingStateMachineArn> \
  --input file://events/order_success.json
```

Consultar o assistente de chat (Express Sync, via Lambda Function URL):

```bash
curl -X POST <ChatAssistantFunctionUrl> \
  -H "Content-Type: application/json" \
  -d '{"orderId": "ORD-1001", "message": "cadê meu pedido?"}'
```

Outros eventos de exemplo em `events/`: pedido inválido (`order_invalid.json`) e pagamento recusado (`order_payment_failed.json`).

## 🧹 Limpeza

```bash
sam delete
```

## ✅ Testes automatizados

O projeto tem 17 testes unitários (`pytest`) cobrindo as 8 funções Lambda, usando *mocks* para Bedrock, DynamoDB, SNS e Step Functions — nenhum teste toca em recursos reais da AWS.

```bash
pip install -r requirements-dev.txt
pytest
```

## 🔄 CI/CD (GitHub Actions)

Dois workflows em [`.github/workflows/`](.github/workflows/):

- **`ci.yml`** — roda em todo push e pull request: instala dependências, executa `pytest`, valida o `template.yaml` com `sam validate --lint` e confirma que `sam build` empacota as Lambdas sem erros. Não precisa de credenciais AWS.
- **`deploy.yml`** — roda apenas em push na branch `main`, reaproveita o `ci.yml` como pré-requisito (o deploy só acontece se os testes passarem) e então faz `sam build && sam deploy` usando **OIDC** (sem access keys de longa duração armazenadas no repositório).

Para habilitar o deploy automático no seu fork:

1. Crie uma IAM Role na sua conta AWS com [trust policy para o OIDC provider do GitHub Actions](https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services) e permissões para os serviços do `template.yaml` (Lambda, Step Functions, DynamoDB, SNS, CloudFormation, S3).
2. No repositório do GitHub, vá em **Settings → Secrets and variables → Actions** e crie o secret `AWS_DEPLOY_ROLE_ARN` com o ARN dessa role.
3. (Opcional) Crie a variável `AWS_REGION` se quiser usar uma região diferente de `us-east-1`.
4. Crie um *environment* chamado `production` em **Settings → Environments** (permite exigir aprovação manual antes do deploy, se desejar).

## 🎯 Como este projeto atende ao desafio

| Requisito do desafio | Onde está implementado |
|---|---|
| Orquestrar o fluxo de pedidos com Step Functions, da recepção à entrega | [`statemachine/order_processing.asl.json`](statemachine/order_processing.asl.json) — `ValidateOrder` → `ProcessPayment` → preparo → saída para entrega → entrega |
| Validação de pedidos | Estado `ValidateOrder`, função [`src/functions/validate_order`](src/functions/validate_order) |
| Integração com serviço de pagamento | Estado `ProcessPayment`, função [`src/functions/process_payment`](src/functions/process_payment) (simulação de gateway, com tratamento de recusa via `Catch`) |
| Atualização de status | Estado `UpdateStatus*`, função [`src/functions/update_status`](src/functions/update_status), persistido no DynamoDB |
| Amazon Bedrock para personalização e eficiência | Função [`src/functions/bedrock_personalize`](src/functions/bedrock_personalize) (mensagens de confirmação, upsell, ETA e agradecimento) e o assistente de chat completo (`ChatAssistantStateMachine`) |
| Experiência otimizada ao cliente | Notificações via SNS com texto gerado por IA (em vez de mensagens estáticas) + assistente de chat que responde dúvidas em linguagem natural sobre o pedido |

Este projeto usa como referência direta os materiais indicados no desafio:
- [AWS Step Functions](https://aws.amazon.com/pt/step-functions/) — conceitos de Standard vs Express Workflows, `Task`/`Choice`/`Parallel`/`Wait`/`Catch`.
- [AWS Step Functions Examples](https://github.com/aws-samples/aws-stepfunctions-examples) — padrões de definição de máquina de estado (ASL) e organização de projeto SAM.
- [Assistente virtual de baixa latência com Serverless e Amazon Bedrock](https://aws.amazon.com/pt/blogs/aws-brasil/como-criar-um-assistente-virtual-de-baixa-latencia-com-multiplos-modelos-usando-serverless-e-amazon-bedrock/) — o padrão de Lambda com Function URL disparando uma Express Workflow síncrona, com prompt chaining entre um modelo de roteamento leve e um modelo de resposta mais robusto, replicado em `ChatAssistantStateMachine`.

## 📚 Documentação adicional

Veja [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) para detalhes de cada estado, prompts usados no Bedrock, tratamento de erro (`Catch`/`Retry`) e decisões de design (por que Standard vs Express, por que separar tarefas de Bedrock em subtarefas pequenas, etc).

## 🛠️ Stack

`AWS Step Functions` · `Amazon Bedrock (Anthropic Claude 3 Haiku/Sonnet)` · `AWS Lambda` · `Amazon DynamoDB` · `Amazon SNS` · `AWS SAM`

## 📄 Licença

MIT — veja [LICENSE](LICENSE).
