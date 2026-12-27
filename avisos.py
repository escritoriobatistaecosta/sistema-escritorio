"""Envia por e-mail os avisos de prazo. Roda no GitHub Actions; usa só a biblioteca padrão.

Variáveis: SUPABASE_URL, SUPABASE_KEY (publishable), AVISOS_TOKEN, SMTP_USUARIO, SMTP_SENHA
(senha de app) e, opcionais, SISTEMA_URL, SMTP_SERVIDOR.
"""
import json
import os
import smtplib
import ssl
import sys
import urllib.request
from email.message import EmailMessage
from itertools import groupby


def rpc(funcao, dados):
    chave = os.environ["SUPABASE_KEY"]
    pedido = urllib.request.Request(
        f'{os.environ["SUPABASE_URL"].rstrip("/")}/rest/v1/rpc/{funcao}', data=json.dumps(dados).encode(),
        headers={"apikey": chave, "Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=60) as resposta:
        return json.load(resposta)


def quando(dias):
    if dias < 0:
        return f"VENCIDO há {-dias} dia(s)"
    return {0: "VENCE HOJE", 1: "vence amanhã"}.get(dias, f"vence em {dias} dias")


def linha(i):
    data = "/".join(reversed(i["data_limite"].split("-")))
    hora = f' às {i["hora"][:5]}' if i.get("hora") else ""
    cabeca = f'• {data}{hora} · {quando(i["dias"])} · {i["tipo"]}'
    if i["restrito"]:  # sigilo: o e-mail não leva o conteúdo
        return f"{cabeca}\n  Registro restrito: abra o sistema para ver."
    partes = [cabeca, f'  {i["descricao"]}']
    if i.get("caso"):
        partes.append(f'  Caso: {i["caso"]}' + (f' · Processo {i["processo"]}' if i.get("processo") else ""))
    if i["sem_responsavel"]:
        partes.append("  Sem responsável definido.")
    return "\n".join(partes)


def montar(destino, itens, remetente):
    urgentes = sum(i["dias"] <= 0 for i in itens)
    msg = EmailMessage()
    msg["From"] = f"Batista & Costa · Prazos <{remetente}>"
    msg["To"] = destino
    msg["Subject"] = (f"URGENTE: {urgentes} prazo(s) vencendo ou vencido(s)" if urgentes
                      else f"{len(itens)} prazo(s) se aproximando")
    texto = f'Olá, {itens[0]["nome"]}.\n\n' + "\n\n".join(linha(i) for i in sorted(itens, key=lambda i: i["dias"]))
    if url := os.environ.get("SISTEMA_URL"):
        texto += f"\n\nAbrir o sistema: {url}"
    texto += ("\n\nEste aviso é um apoio e não substitui o acompanhamento das intimações e publicações."
              "\nBatista & Costa Advocacia")
    msg.set_content(texto)
    return msg


def main(teste=False):
    usuario = os.environ["SMTP_USUARIO"]
    senha = os.environ["SMTP_SENHA"].replace(" ", "")
    pendentes = [] if teste else rpc("avisos_pendentes", {"p_token": os.environ["AVISOS_TOKEN"]})
    if not teste and not pendentes:
        print("Nada a avisar.")
        return 0
    falhas = enviados = 0
    with smtplib.SMTP(os.environ.get("SMTP_SERVIDOR") or "smtp.gmail.com", 587, timeout=60) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(usuario, senha)
        if teste:
            msg = EmailMessage()
            msg["From"] = msg["To"] = usuario
            msg["Subject"] = "Teste dos avisos de prazo"
            msg.set_content("Se você recebeu esta mensagem, o envio de e-mail está funcionando.")
            smtp.send_message(msg)
            print("E-mail de teste enviado.")
            return 0
        for destino, grupo in groupby(pendentes, key=lambda i: i["email"]):
            itens = list(grupo)
            try:
                smtp.send_message(montar(destino, itens, usuario))
            except smtplib.SMTPException as e:
                falhas += 1
                print(f"Falha em um destinatário: {type(e).__name__}")
                continue
            # só marca como enviado o que de fato saiu
            rpc("registrar_avisos", {"p_token": os.environ["AVISOS_TOKEN"], "p_itens": itens})
            enviados += 1
    # o log do GitHub não recebe nomes, e-mails nem conteúdo
    print(f"{enviados} e-mail(s) enviado(s), {falhas} falha(s).")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(teste="--teste" in sys.argv))
