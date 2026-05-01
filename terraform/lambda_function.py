import boto3
import json
import urllib3
import os
from datetime import datetime, timedelta

def get_cost_by_period(ce_client, start_date, end_date):
    """Consulta o Cost Explorer para um período específico."""
    response = ce_client.get_cost_and_usage(
        TimePeriod={
            'Start': start_date.strftime('%Y-%m-%d'),
            'End': end_date.strftime('%Y-%m-%d')
        },
        Granularity='MONTHLY',
        Metrics=['UnblendedCost'],
        GroupBy=[{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
    )
    
    costs = {}
    for group in response['ResultsByTime'][0]['Groups']:
        service_name = group['Keys'][0]
        amount = float(group['Metrics']['UnblendedCost']['Amount'])
        costs[service_name] = amount
    return costs

def lambda_handler(event, context):
    # Inicialização
    ce = boto3.client('ce')
    http = urllib3.PoolManager()
    slack_url = os.environ.get('SLACK_URL')

    # Configuração de Datas
    hoje = datetime.now().date()
    inicio_semana_atual = hoje - timedelta(days=7)
    inicio_semana_passada = hoje - timedelta(days=14)

    # 1. Coleta de Dados
    gastos_atuais = get_cost_by_period(ce, inicio_semana_atual, hoje)
    gastos_passados = get_cost_by_period(ce, inicio_semana_passada, inicio_semana_atual)

    total_atual = sum(gastos_atuais.values())
    total_passado = sum(gastos_passados.values()) if sum(gastos_passados.values()) > 0 else 1

    # 2. Cálculo da Variação
    variacao_global = ((total_atual - total_passado) / total_passado) * 100

    # 3. Definição de Alerta (Cor e Emoji)
    cor_slack = "#2EB67D"  # Verde
    status_emoji = "✅"
    if variacao_global > 15:
        cor_slack = "#E01E5A"  # Vermelho
        status_emoji = "🚨 ALERTA DE ANOMALIA"

    # 4. Construção da Listagem de Serviços
    detalhes_texto = ""
    # Ordenar por custo atual (Top 5)
    servicos_ordenados = sorted(gastos_atuais.items(), key=lambda x: x[1], reverse=True)[:5]

    for servico, valor in servicos_ordenados:
        valor_antigo = gastos_passados.get(servico, 0)
        # Calcula variação individual do serviço
        var_servico = ((valor - valor_antigo) / valor_antigo * 100) if valor_antigo > 0 else 100
        icon = "🔺" if var_servico > 15 else "🔹"
        detalhes_texto += f"{icon} *{servico}*: ${valor:.2f} ({var_servico:+.1f}%)\n"

    # 5. Montagem do Payload para o Slack
    slack_payload = {
        "attachments": [
            {
                "color": cor_slack,
                "blocks": [
                    {
                        "type": "header",
                        "text": {"type": "plain_text", "text": f"{status_emoji} FinOps Semanal"}
                    },
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": f"*Variação:* `{variacao_global:+.1f}%` em relação à semana anterior.\n*Investimento Total:* `${total_atual:.2f} USD`"
                        }
                    },
                    {"type": "divider"},
                    {
                        "type": "section",
                        "text": {"type": "mrkdwn", "text": f"*Top 5 Serviços:*\n{detalhes_texto}"}
                    }
                ]
            }
        ]
    }

    # 6. Envio
    encoded_data = json.dumps(slack_payload).encode('utf-8')
    http.request('POST', slack_url, body=encoded_data, headers={'Content-Type': 'application/json'})

    return {"status": "success", "variacao": variacao_global}