import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
import gspread
load_dotenv()

#  CONFIGURAÇÕES 
GMAIL_USER = os.getenv('GMAIL_USER')
GMAIL_PWD = os.getenv('GMAIL_PWD')
EMAIL_DESTINATARIO= os.getenv('EMAIL_DESTINATARIO') 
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
def criar_msg_vencedor(vencedor):
    """
    Monta o e-mail formatado com o produto que ganhou o menor preço.
    """
    msg = MIMEMultipart('alternative')
    msg['Subject'] = f"MENOR PREÇO: {vencedor['loja']} - {vencedor['preco_str']}"
    msg['From'] = GMAIL_USER
    msg['To'] = EMAIL_DESTINATARIO 

    link_planilha = os.getenv('LINK_PLANILHA', '#')

    corpo_html = f"""
    <html>
    <body style="font-family: Arial, sans-serif;">
        <div style="border: 1px solid #ddd; padding: 20px; border-radius: 8px;">
            <h2 style="color: #28a745;">Alerta de Oferta Encontrada!</h2>
            <p>O monitoramento automático detectou o menor valor para <b>{vencedor['titulo']}</b>.</p>
            
            <p style="font-size: 1.2em;">Loja: <b>{vencedor['loja']}</b></p>
            <p style="font-size: 1.5em; color: #28a745;">Preço: <b>{vencedor['preco_str']}</b></p>
            
            <div style="margin-top: 20px;">
                <a href="{vencedor['link']}" style="background: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Ir para a Loja</a>
                <a href="{link_planilha}" style="background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; margin-left: 10px;">Ver Planilha Completa</a>
            </div>
        </div>
    </body>
    </html>
    """
    msg.attach(MIMEText(corpo_html, 'html'))
    return msg

def enviar_email(msg):
    if not EMAIL_DESTINATARIO:
        print("Erro: EMAIL_DESTINATARIO não configurado no .env")
        return

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as servidor:
            servidor.starttls()
            servidor.login(GMAIL_USER, GMAIL_PWD)
            servidor.sendmail(GMAIL_USER, EMAIL_DESTINATARIO, msg.as_string())
        print(f"E-mail de alerta enviado para: {EMAIL_DESTINATARIO}")
    except Exception as e:
        print(f" Falha ao enviar e-mail: {e}")