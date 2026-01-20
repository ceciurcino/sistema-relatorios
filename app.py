import flet as ft
import asyncio
import pandas as pd
from fpdf import FPDF
from pypdf import PdfReader, PdfWriter
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import os

# --- CONFIGURAÇÕES (PREENCHA AQUI!) ---
MEU_EMAIL = "seuemailgmail.com"  # <--- SEU EMAIL AQUI
MINHA_SENHA = "SENHA_DE_APP_DO_GOOGLE" # <--- SUA SENHA DE APP AQUI
PASTA_SAIDA = "Relatorios_Finais"

async def main(page: ft.Page):
    page.title = "Sistema de Automação"
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK
    page.window_width = 600
    page.window_height = 500

    # --- ELEMENTOS VISUAIS ---
    titulo = ft.Text("Gerador de Relatórios", size=30, weight="bold")
    texto_instrucao = ft.Text("Clique abaixo para iniciar o envio.", size=16)
    
    # Caixa de texto que vai mostrar o que está acontecendo (Log)
    texto_log = ft.Text("Aguardando início...", size=14, color="grey")
    
    barra_progresso = ft.ProgressBar(width=400, color="amber", visible=False)

    # --- A LÓGICA REAL (BACKEND) ---
    async def acao_botao(e):
        # 1. Trava a tela e mostra a barra
        botao.disabled = True
        barra_progresso.visible = True
        texto_log.value = "📂 Lendo banco de dados..."
        texto_log.color = "white"
        page.update()
        await asyncio.sleep(1) # Pequena pausa visual

        try:
            # --- LEITURA DO EXCEL ---
            if not os.path.exists(PASTA_SAIDA):
                os.makedirs(PASTA_SAIDA)
            
            df = pd.read_excel("dados.xlsx")
            df['data_nascimento'] = df['data_nascimento'].astype(str)

            # --- CONEXÃO COM E-MAIL ---
            texto_log.value = "🔌 Conectando ao Gmail..."
            page.update()
            
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(MEU_EMAIL, MINHA_SENHA)

            # --- CICLO DE ENVIOS ---
            total = len(df)
            for index, linha in df.iterrows():
                nome = linha['nome_completo']
                email_destinatario = linha['email_banco']
                
                # Atualiza a mensagem na tela para cada cliente
                texto_log.value = f"⚙️ Processando {index+1}/{total}: {nome}..."
                page.update()
                
                # 1. GERA O PDF
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font("Arial", "B", 14)
                pdf.cell(190, 10, f"RELATÓRIO: {nome}", ln=True, align="C")
                pdf.ln(10)
                pdf.set_font("Arial", size=12)
                pdf.cell(190, 10, f"Banco: {linha['banco']}", ln=True)
                pdf.cell(190, 10, f"Dívida: {linha['data_ultima_aparicao']}", ln=True) # Usando campo disponível
                
                nome_arquivo = f"{PASTA_SAIDA}/{nome}.pdf".replace(" ", "_")
                pdf.output(nome_arquivo)

                # 2. CRIPTOGRAFA (SENHA)
                senha = linha['data_nascimento'].replace("/", "").replace("-", "")
                reader = PdfReader(nome_arquivo)
                writer = PdfWriter()
                for p in reader.pages:
                    writer.add_page(p)
                writer.encrypt(senha)
                with open(nome_arquivo, "wb") as f:
                    writer.write(f)

                # 3. ENVIA EMAIL
                msg = MIMEMultipart()
                msg['From'] = MEU_EMAIL
                msg['To'] = email_destinatario
                msg['Subject'] = f"Relatório Seguro - {nome}"
                msg.attach(MIMEText("Segue anexo protegido.", 'plain'))

                with open(nome_arquivo, "rb") as anexo:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(anexo.read())
                    encoders.encode_base64(part)
                    part.add_header('Content-Disposition', f"attachment; filename={os.path.basename(nome_arquivo)}")
                    msg.attach(part)

                server.sendmail(MEU_EMAIL, email_destinatario, msg.as_string())
                
                # Pausa técnica 
                await asyncio.sleep(0.1)

            # --- FINALIZAÇÃO ---
            server.quit()
            texto_log.value = "✅ Todos os relatórios foram enviados com sucesso!"
            texto_log.color = "green"

        except Exception as erro:
            texto_log.value = f"❌ Erro: {erro}"
            texto_log.color = "red"
            print(erro) # Mostra o erro detalhado no terminal também

        # Destrava tudo
        barra_progresso.visible = False
        botao.disabled = False
        page.update()

    botao = ft.FilledButton("PROCESSAR LISTA", on_click=acao_botao)

    page.add(
        titulo,
        texto_instrucao,
        ft.Divider(),
        texto_log,
        barra_progresso,
        botao
    )

ft.app(main)