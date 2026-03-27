import os
import asyncio
import re
from datetime import datetime

import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from playwright.async_api import async_playwright

load_dotenv()

PRODUTO = "SSD 1TB NVMe" 
FILTRO_PRECO_MIN = 700        # Filtro de R$ 700
MAX_ITENS = 8

CREDENTIALS_FILE = os.getenv('GOOGLE_CREDENTIALS')
SHEET_NAME = os.getenv('SHEET_NAME')
SHEET_ID = os.getenv('SHEET_ID')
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
        # Pega números e vírgula, ignora pontos de milhar
        limpo = re.sub(r'[^\d,]', '', texto).replace(',', '.')
        if limpo.count('.') > 1:
            partes = limpo.split('.')
            limpo = "".join(partes[:-1]) + "." + partes[-1]
        return float(limpo)
    except:
        return 0.0

async def raspar_kabum():
    # URL de busca formatada
    query = PRODUTO.lower().replace(' ', '-')
    url = f"https://www.kabum.com.br/busca/{query}"
    
    resultados = []
    user_data_dir = os.path.join(os.getcwd(), "sessao_kabum")

    async with async_playwright() as p:
        print(f"Acessando Kabum em busca de {PRODUTO}...")
        context = await p.chromium.launch_persistent_context(
            user_data_dir, 
            headless=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
            args=["--disable-blink-features=AutomationControlled""" ],
        )
        page = context.pages[0]

        try:
            await page.goto(url, wait_until='domcontentloaded', timeout=60000)
            await page.wait_for_selector('a[href*="/produto/"]', timeout=20000)
            await asyncio.sleep(2)

            # Pega os cards usando a técnica de link 
            links = await page.locator('a[href*="/produto/"]').all()
            hrefs_vistos = set()

            for link_el in links:
                href = await link_el.get_attribute('href')
                if not href or href in hrefs_vistos: continue
                hrefs_vistos.add(href)

                try:
                    # Lê o texto bruto do card
                    texto_card = await link_el.inner_text()
                    
                    # Procura o preço via Regex (Padrão R$ 0.000,00)
                    match_preco = re.search(r'R\$\s?([\d.]+,\d{2})', texto_card)
                    
                    if match_preco:
                        valor = limpar_preco(match_preco.group(0))
                        
                        # APLICA O SEU FILTRO DE R$ 700
                        if valor < FILTRO_PRECO_MIN: continue

                        # Limpa o título (remove ícones de favoritos)
                        titulo = texto_card.split('\n')[0].replace('', '').strip()
                        if len(titulo) < 5: titulo = texto_card.split('\n')[1].strip()

                        resultados.append({
                            'loja': 'KaBuM',
                            'titulo': titulo,
                            'preco_str': match_preco.group(0),
                            'preco_num': valor,
                            'link': f"https://www.kabum.com.br{href}" if href.startswith('/') else href
                        })
                except: continue
                
                if len(resultados) >= MAX_ITENS: break
            print("----------------------------------------------")
        except Exception as e:
            print(f" Erro na raspagem: {e}")

        await context.close()
    return resultados

async def main():
    lista = await raspar_kabum()
    
    if not lista:
        print("Nenhum SSD acima de R$ 700 encontrado nos primeiros resultados.")
        return

    # Encontra o menor preço entre os que passaram no filtro
    melhor = min(lista, key=lambda x: x['preco_num'])

    print(f" Melhor SSD caro encontrado: {melhor['titulo']} por {melhor['preco_str']}")

    try:
        print(" Salvando no Google Sheets...")
        aba = conectar_planilha()
        aba.append_row([
            datetime.now().strftime('%d/%m/%Y %H:%M'),
            PRODUTO,
            'KaBuM',
            melhor['titulo'],
            melhor['preco_str'],
            melhor['link']
        ], value_input_option='USER_ENTERED')
        print("Dados registrados com sucesso!")
    except Exception as e:
        print(f" Erro na planilha: {e}")


if __name__ == '__main__':
    asyncio.run(main())