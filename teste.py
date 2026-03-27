from playwright.sync_api import sync_playwright
import asyncio
import time
PRODUTO= "relogio"
url = f'https://www.amazon.com.br'
with sync_playwright() as p:
        browser =p.chromium.launch(headless=False)
        page =  browser.new_page()
        print(f'Acessando a Amazon em busca de {PRODUTO}...')
        page.goto(url, wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(3000)
        page.get_by_role('searchbox').fill(PRODUTO)
        page.locator("#nav-search-submit-button").click()
        time.sleep(5)
