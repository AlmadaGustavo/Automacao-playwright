FROM mcr.microsoft.com/playwright/python:v1.42.0-jammy

RUN apt-get update && apt-get install -y cron

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN playwright install chromium

COPY . .

RUN echo "*/30 * * * * cd /app && /usr/local/bin/python3 /app/main.py >> /var/log/cron.log 2>&1" > /etc/cron.d/meu-cron
RUN chmod 0644 /etc/cron.d/meu-cron
RUN crontab /etc/cron.d/meu-cron

# Cria o arquivo de log para o cron não quebrar
RUN touch /var/log/cron.log

# Comando para iniciar o cron em primeiro plano
CMD ["cron", "-f"]