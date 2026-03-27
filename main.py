import asyncio
from datetime import datetime
from dotenv import load_dotenv

# Importando os seus robôs de cada loja
from bot_kabum import raspar_kabum
from bot_pichau import raspar_pichau
from bot_terabyte import raspar_terabyte

import notifier 

load_dotenv()

async def rodar_monitoramento():
    # 1. Executa os 3 scrapers ao mesmo tempo 
    print("Vasculhando KaBuM, Pichau e Terabyte...")
    resultados = await asyncio.gather(
        raspar_kabum(),
        raspar_pichau(),
        raspar_terabyte()
    )
    
    # Unifica as listas 
    todos_produtos = resultados[0] + resultados[1] + resultados[2]

    if not todos_produtos:
        print("⚠️ Nenhum produto encontrado nos critérios de preço.")
        return
    # 2. Encontra o menor preço 
    vencedor = min(todos_produtos, key=lambda x: x['preco_num'])
    print(f"🏆 Vencedor: {vencedor['loja']} | {vencedor['titulo']} | {vencedor['preco_str']}")

    # 3. Salva na Planilha 
    try:
        aba = notifier.conectar_planilha()
        aba.append_row([
            datetime.now().strftime('%d/%m/%Y %H:%M'),
            vencedor['titulo'],
            vencedor['loja'],
            vencedor['preco_str'],
            vencedor['link']
        ], value_input_option='USER_ENTERED')
        print("Dados registrados no Google Sheets.")
    except Exception as e:
        print(f"Erro ao acessar planilha: {e}")

    # 4. DISPARO DO E-MAIL 
    print(f"Enviando alerta para o destinatário ...")
    msg_formatada = notifier.criar_msg_vencedor(vencedor)
    notifier.enviar_email(msg_formatada)

if __name__ == "__main__":
    asyncio.run(rodar_monitoramento())