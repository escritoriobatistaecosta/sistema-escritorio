"""Copia prazos, audiências e limites de protocolo para uma agenda do Google (só do sistema para o Google).

Usa uma "conta de serviço" do Google, com quem a agenda do escritório é compartilhada.
Não depende do Streamlit: o robô diário também usa. Rode `python agenda_google.py` para o robô.
"""
import hashlib
import json
import os
import sys
import threading
from datetime import date, datetime, timedelta
from urllib.parse import quote

API = "https://www.googleapis.com/calendar/v3/calendars/"
ESCOPO = "https://www.googleapis.com/auth/calendar.events"
_trava = threading.Lock()  # duas gravações seguidas não sincronizam ao mesmo tempo


def evento(i):
    """Um item do banco no formato do Google Agenda."""
    titulo = f'{i["tipo"]}: {"registro restrito" if i["restrito"] else i["descricao"]}'
    if i.get("caso"):
        titulo += f' · {i["caso"]}'
    detalhes = [f'Responsável: {i.get("responsavel") or "não definido"}']
    if i.get("processo"):
        detalhes.append(f'Processo: {i["processo"]}')
    detalhes.append("Criado pelo sistema. Altere lá: mudanças feitas aqui não voltam.")
    dia = date.fromisoformat(i["data"])
    if i.get("hora"):
        inicio = datetime.fromisoformat(f'{i["data"]}T{i["hora"][:5]}:00')
        inicio, fim = [{"dateTime": d.isoformat(), "timeZone": "America/Recife"}
                       for d in (inicio, inicio + timedelta(hours=1))]
    else:
        inicio, fim = [{"date": d.isoformat()}
                       for d in (dia, dia + timedelta(days=1))]
    corpo = {"summary": ("✅ " if i["feito"] else "") + titulo, "description": "\n".join(detalhes),
             "start": inicio, "end": fim, "status": "confirmed", "reminders": {"useDefault": True}}
    marca = hashlib.sha256(json.dumps(corpo, sort_keys=True).encode()).hexdigest()[:32]
    corpo["extendedProperties"] = {"private": {"origem": "bc", "marca": marca}}
    return corpo


def sessao_google(conta):
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account
    credencial = service_account.Credentials.from_service_account_info(json.loads(conta), scopes=[ESCOPO])
    return AuthorizedSession(credencial)


def conferir(resposta):
    if resposta.status_code >= 400:
        dica = {403: "compartilhe a agenda com a conta de serviço, permitindo fazer alterações",
                404: "confira o GOOGLE_AGENDA_ID e o compartilhamento da agenda"}.get(resposta.status_code, "")
        raise RuntimeError(f"Google Agenda respondeu {resposta.status_code}. {dica}".strip())
    return resposta


def existentes(http, url):
    """Só os eventos criados pelo sistema: os pessoais da agenda nunca são tocados."""
    achados, pagina = {}, None
    while True:
        r = conferir(http.get(url, params={"privateExtendedProperty": "origem=bc", "maxResults": 2500,
                                           **({"pageToken": pagina} if pagina else {})}, timeout=30)).json()
        for e in r.get("items", []):
            achados[e["id"]] = (e.get("extendedProperties", {}).get("private", {}).get("marca"))
        if not (pagina := r.get("nextPageToken")):
            return achados


def sincronizar(itens, agenda, http):
    """Cria, atualiza e remove o que for preciso. Devolve a contagem."""
    url = f"{API}{quote(agenda, safe='')}/events"
    with _trava:
        atuais = existentes(http, url)
        criados = alterados = removidos = 0
        for i in itens:
            corpo = evento(i)
            if i["id"] not in atuais:
                r = http.post(url, json={**corpo, "id": i["id"]}, timeout=30)
                if r.status_code == 409:  # já existiu e foi apagado: o Google guarda o código
                    r = http.put(f'{url}/{i["id"]}', json=corpo, timeout=30)
                conferir(r)
                criados += 1
            elif atuais[i["id"]] != corpo["extendedProperties"]["private"]["marca"]:
                conferir(http.put(f'{url}/{i["id"]}', json=corpo, timeout=30))
                alterados += 1
        for sobra in set(atuais) - {i["id"] for i in itens}:
            r = http.delete(f"{url}/{sobra}", timeout=30)
            if r.status_code != 410:  # 410: já estava apagado
                conferir(r)
            removidos += 1
    return {"criados": criados, "alterados": alterados, "removidos": removidos}


def main():
    agenda, conta = os.environ.get("GOOGLE_AGENDA_ID"), os.environ.get("GOOGLE_CONTA_SERVICO")
    if not (agenda and conta):
        print("Google Agenda não configurado.")
        return 0
    from avisos import rpc
    itens = rpc("agenda_itens", {"p_token": os.environ["AVISOS_TOKEN"]})
    r = sincronizar(itens, agenda, sessao_google(conta))
    print(f'Agenda: {r["criados"]} criado(s), {r["alterados"]} alterado(s), {r["removidos"]} removido(s).')
    return 0


if __name__ == "__main__":
    sys.exit(main())
