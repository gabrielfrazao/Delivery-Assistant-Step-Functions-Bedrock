# Arquitetura — Delivery Assistant

## Por que duas máquinas de estado?

| | `OrderProcessingStateMachine` | `ChatAssistantStateMachine` |
|---|---|---|
| Tipo | **Standard** | **Express (Sync)** |
| Duração | Minutos a horas (tem `Wait`) | Milissegundos/poucos segundos |
| Disparo | Assíncrono (evento de novo pedido) | Síncrono, via Lambda Function URL |
| Motivo da escolha | Standard Workflows suportam execuções longas, `Wait` states e reprocessamento com histórico auditável — essencial para acompanhar um pedido do pagamento até a entrega. | Express Sync retorna o resultado diretamente para quem chamou (a Lambda), com baixíssima latência — ideal para uma pergunta de chat que precisa de resposta imediata. |

Essa separação segue a mesma lógica do padrão apresentado no [blog da AWS sobre assistente virtual de baixa latência](https://aws.amazon.com/pt/blogs/aws-brasil/como-criar-um-assistente-virtual-de-baixa-latencia-com-multiplos-modelos-usando-serverless-e-amazon-bedrock/): usar Express Workflows para orquestrar chamadas curtas ao Bedrock por trás de uma Lambda com Function URL, e reservar Standard Workflows para processos de negócio mais longos.

## Prompt Chaining: por que várias chamadas pequenas ao Bedrock em vez de uma só?

Em vez de um único prompt que tenta gerar confirmação + upsell + ETA + agradecimento de uma vez, cada tarefa da Step Function chama o Bedrock com um **prompt curto e focado em uma única saída**:

- Reduz o número de tokens de saída → menor custo e menor latência.
- Facilita testar/trocar modelo por tarefa (ex.: um modelo mais barato para classificar intenção, um modelo mais robusto só na resposta final).
- Cada subtarefa fica fácil de testar isoladamente (`events/` traz exemplos para isso).
- Erros ficam isolados: se a geração de upsell falhar, isso não compromete a confirmação do pedido (as duas rodam em paralelo, no estado `GenerateCustomerMessages`).

## Estados usados e por quê

- **Task** — toda chamada a uma Lambda (validação, pagamento, Bedrock, DynamoDB, SNS).
- **Choice** — decide o caminho: pedido válido?, pagamento aprovado?, intenção é sobre status do pedido?
- **Parallel** — gera a mensagem de confirmação e a sugestão de upsell ao mesmo tempo, sem uma esperar a outra.
- **Wait** — simula o tempo de preparo, deslocamento e entrega (em produção, esses `Wait` poderiam ser substituídos por um padrão *Wait for Callback* com `waitForTaskToken`, disparado por um evento real do restaurante/entregador via EventBridge).
- **Retry** — em `ValidateOrder`, tolera falhas transitórias de invocação da Lambda.
- **Catch** — em `ProcessPayment`, captura `PaymentDeclinedError` e direciona para o fluxo de notificação de falha, em vez de a execução simplesmente falhar sem avisar o cliente.
- **Fail / Succeed** — encerram a execução com um status claro no histórico do Step Functions (essencial para auditoria e observabilidade).

## Modelos do Amazon Bedrock

- `anthropic.claude-3-haiku-20240307-v1:0` — usado nas tarefas curtas e de alta frequência: mensagens de confirmação/upsell/ETA/agradecimento e classificação de intenção no chat. Prioriza velocidade e custo.
- `anthropic.claude-3-sonnet-20240229-v1:0` — usado apenas na resposta final do chat ao cliente, onde a qualidade da escrita importa mais.

Os IDs de modelo são parametrizados no `template.yaml` (`BedrockFastModelId` / `BedrockQualityModelId`), então é possível trocar por outros modelos disponíveis na sua conta sem alterar código.

## Possíveis evoluções

- Trocar os `Wait` fixos do ciclo do pedido por integração real com o sistema do restaurante/entregador via **Task Token** (`waitForTaskToken`) e EventBridge.
- Adicionar uma **Knowledge Base do Bedrock** para o `ChatRespondFunction` responder perguntas sobre cardápio/políticas usando RAG de verdade (hoje o "contexto" é o status estruturado do DynamoDB).
- Adicionar uma tabela de idempotência para evitar reprocessar o mesmo `orderId` duas vezes.
- Observabilidade: X-Ray já habilitado (`Tracing: Active` no `template.yaml`); adicionar dashboards no CloudWatch para tempo de execução por estado.
