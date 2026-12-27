"""Robô diário: busca intimações (DJEN) e, se ativado, andamentos (DataJud).

Usa as mesmas variáveis do avisos.py. DATAJUD_CHAVE é opcional e liga os andamentos.
"""
import os
import smtplib
import ssl
import sys
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from itertools import groupby

import integracoes
from avisos import rpc


def email_intimacoes(novas):
    usuario, senha = os.environ.get("SMTP_USUARIO"), os.environ.get("SMTP_SENHA", "").replace(" ", "")
    if not (usuario and senha and novas):
        return
    with smtplib.SMTP(os.environ.get("SMTP_SERVIDOR") or "smtp.gmail.com", 587, timeout=60) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(usuario, senha)
        for destino, grupo in groupby(novas, key=lambda i: i["email"]):
            itens = list(grupo)
            linhas = []
            for i in itens:
                data = "/".join(reversed(i["data"].split("-")))
                if i["restrito"]:
                    linhas.append(f"• {data} · registro restrito: abra o sistema.")
                else:
                    linhas.append(f'• {data} · {i["tribunal"] or ""} · {i["processo"] or "sem número"} {i["caso"] or ""}')
            msg = EmailMessage()
            msg["From"], msg["To"] = f"Batista & Costa · Intimações <{usuario}>", destino
            msg["Subject"] = f"{len(itens)} nova(s) intimação(ões)"
            msg.set_content(f'Olá, {itens[0]["nome"]}.\n\n' + "\n".join(linhas) +
                            "\n\nLeia o texto no sistema, em Intimações, e confira no diário oficial.")
            smtp.send_message(msg)


def main():
    token = os.environ["AVISOS_TOKEN"]
    hoje = datetime.now(timezone(timedelta(hours=-3))).date()
    inicio = (hoje - timedelta(days=int(os.environ.get("DIAS_BUSCA") or 7))).isoformat()
    falhas, novas = 0, []
    for oab in rpc("oabs_monitoradas", {"p_token": token}):
        try:
            itens = integracoes.buscar_djen(oab["numero"], oab["uf"], inicio, hoje.isoformat())
        except Exception as e:  # o log não recebe número de OAB nem conteúdo
            falhas += 1
            print(f"DJEN falhou: {type(e).__name__} {getattr(e, 'code', '')}")
            continue
        if itens:
            novas += rpc("registrar_intimacoes",
                         {"p_token": token, "p_itens": [{**i, "advogado_id": oab["advogado_id"]} for i in itens]})
    print(f"Intimações novas: {len(novas)}")
    email_intimacoes(sorted(novas, key=lambda i: i["email"]))

    if chave := os.environ.get("DATAJUD_CHAVE"):
        total = 0
        for p in rpc("processos_monitorados", {"p_token": token}):
            try:
                movs = integracoes.buscar_datajud(p["numero"], chave)
            except Exception as e:
                falhas += 1
                print(f"DataJud falhou: {type(e).__name__} {getattr(e, 'code', '')}")
                continue
            if movs:
                total += rpc("registrar_andamentos",
                             {"p_token": token, "p_itens": [{**m, "caso_id": p["caso_id"]} for m in movs]})
        print(f"Andamentos novos: {total}")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
