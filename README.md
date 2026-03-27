# Bot de Monitoramento de Preços

Este projeto consiste em 3 bots utilizando **Python** e **Playwright** para monitorar preços de SSDs nas lojas KaBuM, Pichau e Terabyte.

## Tecnologias
- Python 3
- Playwright (Web Scraping)
- Docker & Docker Compose
- Google Sheets API (gspread)
- Gmail (SMTP)
- Cron (Agendamento)

## Como rodar
1. Clone o repositório.
2. Crie um arquivo `.env` baseado no exemplo abaixo.
3. Coloque seu `credentials.json` (Google Cloud) na raiz.
4. Execute o comando:
   ```bash
   docker-compose up --build