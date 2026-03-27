import asyncio
from datetime import datetime
from dotenv import load_dotenv
import os

# Importando os seus robôs
from bot_kabum import raspar_kabum
from bot_pichau import raspar_pichau
from bot_tera import raspar_terabyte

import notifier 

load_dotenv()

async def rodar_monitoramento():
    print("Iniciando busca em todas as lojas...")
    
    # Executa os 3 scrapers ao mesmo tempo
    resultados = await asyncio.gather(
        raspar_kabum(),
        raspar_pichau(),
        raspar_terabyte()
    )
    lojas = ['KaBuM', 'Pichau', 'Terabyte']
    vencedores_por_loja = []
    # Encontra o menor preço de cada loja
    for i, lista_da_loja in enumerate(resultados):
        if lista_da_loja and isinstance(lista_da_loja, list):
            # Acha o menor preço apenas desta loja específica
            melhor_da_loja = min(lista_da_loja, key=lambda x: x['preco_num'])
            # Garante que o nome da loja esteja correto
            melhor_da_loja['loja'] = lojas[i]
            vencedores_por_loja.append(melhor_da_loja)

    if not vencedores_por_loja:
        print("Nenhum produto encontrado.")
        return

    # Salva todos os vencedores na Planilha
    try:
        aba = notifier.conectar_planilha()
        agora = datetime.now().strftime('%d/%m/%Y %H:%M')
        
        for item in vencedores_por_loja:
            aba.append_row([
                agora,
                item['titulo'],
                item['loja'],
                item['preco_str'],
                item['link']
            ], value_input_option='USER_ENTERED')
        
        print(f" {len(vencedores_por_loja)} ofertas registradas no Google Sheets.")
    except Exception as e:
        print(f"Erro ao acessar planilha: {e}")

    #  Disparo para enviar email 
    vencedor_geral = min(vencedores_por_loja, key=lambda x: x['preco_num'])
    print(f"Enviando alerta do melhor preço geral ({vencedor_geral['loja']})...")
    msg_formatada = notifier.criar_msg_vencedor(vencedor_geral)
    notifier.enviar_email(msg_formatada)
if __name__ == "__main__":
    asyncio.run(rodar_monitoramento())