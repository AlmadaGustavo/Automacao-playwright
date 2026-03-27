from playwright.async_api import async_playwright
import asyncio 
from datetime import datetime
# import dotenv

# load_dotenv()

URL = "https://www.amazon.com.br/"
PRODUTO= "relogio"
SELETOR_ITEM = 'div[data-component-type="s-search-result"]'
MAX_RESULTADOS= 20
SELETOR_TITULO= "h2.a-size-base-plus"
SELETOR_LINK = SELETOR_TITULO
SELETOR_PRECO_INTEIRO = '.a-price-whole'
SELETOR_PRECO_FRACAO = '.a-price-fraction'
SELETOR_PRECO = '.a-price .a-offscreen'

'''def conectar_planilha():
    scope = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive',
    ]

    cred = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=scope)
    client = gspread.authorize(cred)

    planilha = client.open(SHEET_NAME)
    aba = planilha.sheet1

    # cria um cabeçalho se a planilha estiver vazia.
    if not aba.row_values(1):
        aba.append_row(
            ['Data/Hora', 'String de Busca', 'Titulo',
              'Preço (R$)', 'Link', 'Oferta?'],
              value_input_option='USER_ENTERED'
        )
        print('Cabeçalho criado na planilha.')
    return aba
'''
def salvar_planilha(aba, resultados):
    agora = datetime.now().strftime('%d/%m/%Y %H:%M')
    linhas = []

    for r in resultados:
        oferta = 'SIM' if r['preco'] <= PRECO_LIMITE else 'NAO'
        
        linhas.append([
            agora,
            PRODUTO,
            r['titulo'],
            r['preco'],
            r['link'],
            oferta,
        ])

    aba.append_rows(linhas, value_input_option='USER_ENTERED')
    print(f'{len(linhas)} linhas adicionadas na planilha.')


async def raspar_amazon():
    url = f'https://www.amazon.com.br'
    resultados = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        print(f'Acessando a Amazon em busca de {PRODUTO}...')
        await page.goto(url, wait_until='domcontentloaded', timeout=20000)
        await page.wait_for_selector(timeout=3000)
        await page.get_by_role('searchbox').fill(PRODUTO)
        await page.locator("#nav-search-submit-button").click()

        itens = await page.locator(SELETOR_ITEM).all()
        itens = itens[:MAX_RESULTADOS]
        print(f'{len(itens)} itens encontrados. Extraindo informações...')

        for item in itens:
            patrocinado = await item.locator('.puis-sponsored-label-text').count()
            if patrocinado > 0:
                continue 
            try:
                el = item.locator(SELETOR_TITULO).first
                titulo = await el.inner_text(timeout=2000)
                link = await el.get_attribute('href', timeout=2000)
                link = link.split('?')[0]
            except Exception:
                titulo = 'nao tem'
                link = 'nao tem'

            try:
                preco = await item.locator(SELETOR_PRECO).first.inner_text(timeout=2000)
                preco = float(preco.replace('.', '').replace(',', '.'))
            except Exception:
                preco = None

            resultados.append({
                'titulo': titulo,
                'preco': preco,
                'link': link,
            })

        await browser.close()

    return resultados

'''async def main():
    todas_noticias = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        url = URL_PORTAL

        for pagina in range(1, PAGS + 1):
            print(f'[Pagina {pagina}/{PAGS}] Acessando: {url}')
            noticias = await raspar_pagina(page, url)
            todas_noticias.extend(noticias)
            print(f'{len(noticias)} noticias coletadas.')

            if pagina < PAGS:
                more_link = page.locator('a.morelink')
                href = await more_link.get_attribute('href')
                url = f'{URL_PORTAL}/{href}'

        await browser.close()

    # pos-processamento
    # ordenar a lista de noticias
    todas_noticias.sort(key=lambda x: x['score'], reverse=True)
    with open(FILE, 'w', encoding='utf-8') as f:
        json.dump(todas_noticias, f, ensure_ascii=False, indent=2)

    total = len(todas_noticias)
    print(f'Concluido\nTotal de {total} noticias salvas no arquivo.')
    print('Top 3 noticias mais votadas:')
    for n in todas_noticias[:3]:
        print(f"{n['score']} pts | {n['titulo'][:50]}")
'''
