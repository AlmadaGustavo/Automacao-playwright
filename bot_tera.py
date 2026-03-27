import os
import asyncio
import re
from datetime import datetime

import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from playwright.async_api import async_playwright

load_dotenv()

#  CONFIGURAÇÕES 
PRODUTO = "SSD 1TB NVMe" 
FILTRO_PRECO_MIN = 700  
MAX_ITENS = 10 

CREDENTIALS_FILE = os.getenv('GOOGLE_CREDENTIALS')
SHEET_NAME = os.getenv('SHEET_NAME')
SHEET_ID = os.getenv('SHEET_ID')
# Seletores específicos da Terabyteshop 
SELETOR_CARDS = '.product-item' 
SELETOR_TITULO = '.product-item__name h2'
SELETOR_PRECO_VISTA = '.product-item__new-price span'

def conectar_planilha():
    scope = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
    cred = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=scope)
    client = gspread.authorize(cred)
    planilha = client.open_by_key(SHEET_ID)
    aba = planilha.sheet1

    if not aba.row_values(1):
        aba.append_row(['Data/Hora', 'Busca', 'Loja', 'Titulo', 'Preço (R$)', 'Link'], value_input_option='USER_ENTERED')
    return aba

def limpar_preco(texto):
    try:
        # Remove R$, pontos de milhar e converte vírgula em ponto decimal
        limpo = re.sub(r'[^\d,]', '', texto).replace('.', '').replace(',', '.')
        return float(limpo)
    except:
        return float('inf')

async def raspar_terabyte():
    url = f"https://www.terabyteshop.com.br/busca?str={PRODUTO.replace(' ', '+')}"
    resultados = []
    user_data_dir = os.path.join(os.getcwd(), "sessao_terabyte")

    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir, 
            headless=True, 
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
            args=["--disable-blink-features=AutomationControlled"]
        )
        page = context.pages[0]

        print(f'Acessando Terabyte em busca de {PRODUTO}...')
        try:
            await page.goto(url, wait_until='domcontentloaded', timeout=60000)

            # Espera os produtos aparecerem
            await page.wait_for_selector(SELETOR_CARDS, timeout=15000)
            
            # Scroll necessário para carregar o Lazy Load da Terabyte
            await page.mouse.wheel(0, 800)
            await asyncio.sleep(2)

            itens_detectados = await page.locator(SELETOR_CARDS).all()
            itens = itens_detectados[:MAX_ITENS]
            
            print(f'{len(itens)} itens detectados. Filtrando ofertas...')

            for item in itens:
                try:
                    titulo = await item.locator(SELETOR_TITULO).inner_text(timeout=3000)
                    
                    # Captura o preço à vista (PIX/Boleto)
                    el_preco = item.locator(SELETOR_PRECO_VISTA).first
                    if await el_preco.count() > 0:
                        preco_str = await el_preco.inner_text(timeout=3000)
                        preco_num = limpar_preco(preco_str)
                    else:
                        continue

                    # FILTRO DE PREÇO (Mínimo de R$ 700)
                    if preco_num < FILTRO_PRECO_MIN: continue

                    # Captura o link do produto
                    link_raw = await item.locator('a.product-item__name').get_attribute('href')
                    link_completo = link_raw if link_raw.startswith('http') else f"https://www.terabyteshop.com.br{link_raw}"

                    resultados.append({
                        'titulo': titulo.strip(),
                        'preco_str': f"R$ {preco_num:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'),
                        'preco_num': preco_num,
                        'link': link_completo
                    })
                    print(f"{titulo[:35]}... | R$ {preco_num:.2f}")
                except: continue
            print("----------------------------------------------")
        except Exception as e:
            print(f"Erro na raspagem: {e}")
            
        await context.close()
    return resultados

async def main():
    todos_resultados = await raspar_terabyte()
    
    if not todos_resultados:
        print("Nenhum resultado encontrado acima do filtro de preço.")
        return

    # Encontra o campeão de preço baixo da Terabyte
    menor = min(todos_resultados, key=lambda x: x['preco_num'])

    print(f"Menor preço Terabyte: {menor['preco_str']}")
    
    try:
        aba = conectar_planilha()
        agora = datetime.now().strftime('%d/%m/%Y %H:%M')
        
        # Salvando com a coluna 'Loja' para facilitar sua comparação futura
        aba.append_row([
            agora,
            PRODUTO,
            'Terabyte',
            menor['titulo'],
            menor['preco_str'],
            menor['link']
        ], value_input_option='USER_ENTERED')
        
        print(f"Sucesso! Dados da Terabyte registrados.")
    except Exception as e:
        print(f"Erro ao salvar no Sheets: {e}")

if __name__ == '__main__':
    asyncio.run(main())