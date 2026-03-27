import os
import asyncio
import re
from datetime import datetime

import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from playwright.async_api import async_playwright

load_dotenv()

# CONFIGURAÇÕES 
PRODUTO = "SSD 1TB NVMe" 
FILTRO_PRECO_MIN = 700  
MAX_ITENS = 10 

CREDENTIALS_FILE = os.getenv('GOOGLE_CREDENTIALS')
SHEET_NAME = os.getenv('SHEET_NAME')
SHEET_ID = os.getenv('SHEET_ID')
# Seletores da Pichau
SELETOR_CARDS = 'div[data-testid="product-card"]' 
SELETOR_TITULO = 'h2'
SELETOR_PRECO_VISTA = 'div[class*="price_vista"]'

def conectar_planilha():
    scope = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
    cred = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=scope)
    client = gspread.authorize(cred)
    planilha = client.open_by_key(SHEET_ID)
    print(f"DEBUG: Conectado na planilha: {planilha.title}")
    print(f"DEBUG: ID da planilha: {planilha.id}")
    aba = planilha.sheet1

    # Verifica se a primeira linha está vazia para colocar o cabeçalho
    # row_values(1) retorna uma lista. Se estiver vazia, adicionamos o cabeçalho.
    if not aba.row_values(1):
        print("Criando cabeçalho na planilha...")
        aba.append_row(['Data/Hora', 'Busca', 'Loja', 'Titulo', 'Preço (R$)', 'Link'], value_input_option='USER_ENTERED')
    
    # IMPORTANTE: A função DEVE retornar o objeto 'aba' aqui embaixo, 
    # fora do 'if', para que o resto do código possa usá-lo.
    return aba

def limpar_preco(texto):
    try:
        # Pega números e vírgula, ignora pontos de milhar
        limpo = re.sub(r'[^\d,]', '', texto).replace('.', '').replace(',', '.')
        return float(limpo)
    except:
        return float('inf')

async def raspar_pichau():
    url = f"https://www.pichau.com.br/search?q={PRODUTO.replace(' ', '%20')}"
    resultados = []
    user_data_dir = os.path.join(os.getcwd(), "sessao_pichau")

    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir, 
            headless=True, 
            args=["--disable-blink-features=AutomationControlled"]
        )
        page = context.pages[0]

        print(f'Acessando Pichau em busca de {PRODUTO}...')
        try:
            await page.goto(url, wait_until='networkidle', timeout=40000)
            
            # Pequeno scroll para carregar imagens e preços
            await page.mouse.wheel(0, 500)
            await asyncio.sleep(2)

            # Aguarda os títulos aparecerem
            await page.wait_for_selector(SELETOR_TITULO, timeout=15000)
            
            itens_detectados = await page.locator(SELETOR_CARDS).all()
            if not itens_detectados:
                # Fallback caso o data-testid mude
                itens_detectados = await page.locator('a:has(h2)').all()
            
            itens = itens_detectados[:MAX_ITENS]
            print(f'{len(itens)} itens detectados. Analisando valores...')

            for item in itens:
                try:
                    titulo = await item.locator(SELETOR_TITULO).inner_text()
                    
                    # Tenta buscar diretamente o preço à vista
                    el_preco = item.locator(SELETOR_PRECO_VISTA).first
                    
                    if await el_preco.count() > 0:
                        preco_str = await el_preco.inner_text()
                        preco_num = limpar_preco(preco_str)
                    else:
                        # Fallback via texto bruto do card
                        texto_card = await item.inner_text()
                        match_precos = re.findall(r'R\$\s?[\d.]*,\d{2}', texto_card)
                        if not match_precos: continue
                        
                        # Pega o valor que não seja parcela
                        precos_convertidos = [limpar_preco(p) for p in match_precos]
                        preco_num = min(precos_convertidos)

                    # FILTRO DE R$ 700
                    if preco_num < FILTRO_PRECO_MIN: continue

                    href = await item.get_attribute('href')
                    link_final = f"https://www.pichau.com.br{href}" if href.startswith('/') else href

                    resultados.append({
                        'titulo': titulo,
                        'preco_str': f"R$ {preco_num:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'),
                        'preco_num': preco_num,
                        'link': link_final
                    })
                    print(f" {titulo[:30]} | R$ {preco_num:.2f}")
                except: continue
            print("----------------------------------------------")
        except Exception as e:
            print(f" Erro no carregamento: {e}")

        await context.close()
    return resultados

async def main():
    todos_resultados = await raspar_pichau()
    
    if not todos_resultados:
        print(" Nenhum resultado encontrado acima do preço mínimo.")
        return

    # Pega o menor valor da lista
    menor = min(todos_resultados, key=lambda x: x['preco_num'])

    print(f' 🔍 Iniciando tentativa de salvamento...')
    try:
        # 1. Tenta conectar
        aba = conectar_planilha()
        print(f" 🟢 Objeto da aba obtido: {aba}")

        # 2. Tenta formatar a data
        agora = datetime.now().strftime('%d/%m/%Y %H:%M')
        
        # 3. Tenta escrever
        aba.append_row([
            agora, PRODUTO, 'Pichau', menor['titulo'], menor['preco_str'], menor['link']
        ], value_input_option='USER_ENTERED')
        
        print(f" ✅ TUDO OK! Verifique a planilha agora.")

    except Exception as e:
        # Removi o filtro do "200" para podermos ver o erro de verdade no console
        print(f" ❌ ERRO DETECTADO:")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(main())