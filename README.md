🚀 AWS FinOps Bot: Monitoramento Semanal de Custos

Este projeto faz parte do meu portifório de estudos de autmação. É uma solução automatizada de FinOps que monitora os custos de infraestrutura na AWS e envia um relatório detalhado diretamente para um canal do Slack.

📋 Sobre o Projeto

O bot foi desenvolvido para evitar surpresas na fatura mensal da AWS. Ele compara os gastos da semana atual com a anterior e alerta a equipe caso haja uma variação significativa.

Principais Funcionalidades:

Análise de Variação: Calcula a diferença percentual de gastos entre semanas.

Top 5 Serviços: Lista quais serviços da AWS estão consumindo mais orçamento.

Alertas Visuais: Envia mensagens formatadas no Slack com indicadores de cor (Barra vermelha para alertas).

Infraestrutura como Código (IaC): Todo o deploy é feito via Terraform para garantir repetibilidade e segurança.

🛠️ Tecnologias Utilizadas

Python 3.12 (Boto3 para integração com AWS Cost Explorer).

Terraform (Provisionamento de Lambda, IAM, EventBridge).

AWS Lambda (Execução Serverless do script).

AWS EventBridge (Agendamento cron semanal).

Slack Webhooks (Notificações em tempo real).