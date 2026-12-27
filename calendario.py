"""Calendário de prazos, audiências, compromissos e limites de protocolo."""
import calendar
from datetime import date, timedelta
from html import escape
from threading import Thread
from urllib.parse import quote

import streamlit as st

import campos
import pandas as pd

from base import conexao, editor, hoje, imprimir, janela, ler, pode, rotulo
from regras import somar_meses


def config_google():
    try:
        agenda, conta = st.secrets.get("GOOGLE_AGENDA_ID"), st.secrets.get("GOOGLE_CONTA_SERVICO")
    except Exception:
        return None
    return (agenda, conta) if agenda and conta else None


def links_google():
    """Atalhos para quem tem acesso à agenda compartilhada (o link não libera acesso a ninguém)."""
    try:
        agenda = st.secrets.get("GOOGLE_AGENDA_ID")
    except Exception:
        return
    if not agenda:
        return
    codigo = quote(agenda, safe="")
    with st.container(horizontal=True):
        st.link_button("📅 Adicionar à minha Google Agenda", f"https://calendar.google.com/calendar/render?cid={codigo}")
        st.link_button("Abrir no Google Agenda",
                       f"https://calendar.google.com/calendar/embed?src={codigo}&ctz=America%2FRecife")
    with st.expander("ID da agenda"):
        st.code(agenda, language=None)
        st.caption("Só funciona para as contas Google com quem a agenda foi compartilhada.")


def sincronizar_agora():
    """Sincroniza e mostra o resultado (botão do calendário)."""
    import agenda_google
    agenda, conta = config_google()
    try:
        itens = conexao().rpc("agenda_itens", {}).execute().data
        r = agenda_google.sincronizar(itens, agenda, agenda_google.sessao_google(conta))
    except Exception as e:
        texto = str(e) if isinstance(e, RuntimeError) else f"Confira a configuração. ({type(e).__name__})"
        st.error(f"Não foi possível sincronizar. {texto}")
        return
    st.success(f'Google Agenda em dia: {r["criados"]} criado(s), {r["alterados"]} alterado(s), '
               f'{r["removidos"]} removido(s).')


def sincronizar_em_segundo_plano():
    """Depois de salvar um prazo ou caso: envia ao Google sem atrasar a tela.
    Se falhar, o botão do calendário mostra o erro e o robô diário tenta de novo."""
    config = config_google()
    if not config or not pode(campos.OPERACAO):
        return
    try:
        itens = conexao().rpc("agenda_itens", {}).execute().data  # a leitura fica na thread da tela
    except Exception:
        return

    def enviar():
        import agenda_google
        try:
            agenda_google.sincronizar(itens, config[0], agenda_google.sessao_google(config[1]))
        except Exception as e:
            print(f"Google Agenda: {type(e).__name__}")

    Thread(target=enviar, daemon=True).start()

MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro",
         "Novembro", "Dezembro"]
ENCERRADOS = ("Arquivado", "Encerrado", "Cancelado ou não recomendado")


def eventos(prazos, casos, local):
    """Junta os prazos com os limites de protocolo. `local` converte data e hora para a data daqui."""
    nomes = {c["id"]: c["titulo"] for c in casos}
    lista = [{"tabela": "prazos", "id": p["id"], "data": p["data_final"], "hora": (p["hora"] or "")[:5],
              "tipo": p["tipo"], "texto": p["descricao"], "caso": nomes.get(p["caso_id"], ""),
              "responsavel": p["responsavel_id"], "feito": p["status"] == "Concluído"}
             for p in prazos if p["data_final"] and p["status"] != "Cancelado" and p["tipo"] != "Movimentação"]
    lista += [{"tabela": "casos", "id": c["id"], "data": local(c["data_limite"]), "hora": "", "tipo": "Protocolo",
               "texto": "Limite de protocolo", "caso": c["titulo"], "responsavel": c["responsavel_id"], "feito": False}
              for c in casos if c["data_limite"] and not c["numero_processo"] and not c["arquivado"]
              and c["etapa"] not in ENCERRADOS]
    return sorted(lista, key=lambda e: (e["data"], e["hora"]))


def classe(e, dia_atual):
    if e["feito"]:
        return "feito"
    dias = (date.fromisoformat(e["data"]) - dia_atual).days
    return "vencido" if dias < 0 else "urgente" if dias <= 3 else "normal"


def grade(ano, mes, lista, dia_atual):
    por_dia = {}
    for e in lista:
        por_dia.setdefault(e["data"], []).append(e)
    html = ['<div class="calendario">', *(f'<div class="semana">{d}</div>' for d in
                                          ("Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"))]
    for semana in calendar.Calendar(firstweekday=6).monthdatescalendar(ano, mes):
        for d in semana:
            extra = (" fora" if d.month != mes else "") + (" hoje" if d == dia_atual else "")
            extra += "" if d.isoformat() in por_dia or d == dia_atual else " vazio"
            nome = ("seg", "ter", "qua", "qui", "sex", "sáb", "dom")[d.weekday()]
            html.append(f'<div class="dia{extra}"><b>{d.day}<i>/{d.month:02d} · {nome}</i></b>')
            for e in por_dia.get(d.isoformat(), []):
                dica = escape(" · ".join(x for x in (e["tipo"], e["hora"], e["texto"], e["caso"]) if x))
                html.append(f'<span class="{classe(e, dia_atual)}" title="{dica}">'
                            f'{escape((e["hora"] + " " if e["hora"] else "") + e["texto"])}</span>')
            html.append("</div>")
    return "".join(html) + "</div>"


def abrir(tabela, id_):
    st.session_state.abrir = (tabela, id_)


def mover(passos):
    if passos is None:
        st.session_state.mes = hoje().replace(day=1)
    else:
        st.session_state.mes = somar_meses(st.session_state.mes, passos, 1)


def calendario():
    from base import data_local
    perfis = {p["id"]: p["nome"] for p in ler("perfis")}
    st.session_state.setdefault("mes", hoje().replace(day=1))
    mes, h = st.session_state.mes, hoje()
    barra = st.container(key="barra_mes")  # no celular os três botões ficam na mesma linha
    a, b, c, d, e = barra.columns([.7, .7, .7, 3, 1.6], vertical_alignment="center")
    a.button("◀", on_click=mover, args=(-1,), key="mes_antes", width="stretch", help="Mês anterior")
    b.button("Hoje", on_click=mover, args=(None,), key="mes_hoje", width="stretch")
    c.button("▶", on_click=mover, args=(1,), key="mes_depois", width="stretch", help="Próximo mês")
    d.markdown(f"#### {MESES[mes.month - 1]} de {mes.year}")
    grava = pode(campos.OPERACAO)
    novo = grava and e.button("➕ Novo prazo", type="primary", width="stretch", key="novo_prazos")
    meus = st.toggle("Só os meus", key="so_meus")
    if grava and config_google() and st.button("🔄 Sincronizar com o Google Agenda", key="sync_google"):
        sincronizar_agora()
    if grava:
        links_google()
    lista = eventos(ler("prazos"), ler("casos"), data_local)
    if meus:
        lista = [x for x in lista if x["responsavel"] == st.session_state.eu["id"]]
    st.html(grade(mes.year, mes.month, lista, h))

    abertos = [x for x in lista if not x["feito"]]
    ate = (h + timedelta(days=30)).isoformat()
    grupos = [("Vencidos", [x for x in abertos if x["data"] < h.isoformat()]),
              ("Próximos 30 dias", [x for x in abertos if h.isoformat() <= x["data"] <= ate])]
    for titulo, itens in grupos:
        st.subheader(f"{titulo} ({len(itens)})")
        if not itens:
            st.caption("Nada por aqui.")
        for x in itens:
            sinal = {"vencido": "🔴", "urgente": "🟠", "normal": "🔵"}[classe(x, h)]
            data = "/".join(reversed(x["data"].split("-")))
            partes = [f'{sinal} {data} {x["hora"]}'.strip(), x["tipo"], x["texto"], x["caso"],
                      perfis.get(x["responsavel"], "sem responsável")]
            st.button(" · ".join(p for p in partes if p), key=f'ev_{x["tabela"]}_{x["id"]}', width="stretch",
                      on_click=abrir, args=(x["tabela"], x["id"]), disabled=not grava)

    def linhas(itens):
        return pd.DataFrame([{"Data": "/".join(reversed(x["data"].split("-"))), "Hora": x["hora"], "Tipo": x["tipo"],
                              "Descrição": x["texto"], "Caso": x["caso"], "Responsável": perfis.get(x["responsavel"], "")}
                             for x in itens])

    do_mes = [x for x in lista if x["data"].startswith(mes.strftime("%Y-%m"))]
    imprimir(f"Agenda - {MESES[mes.month - 1]} de {mes.year}",
             [("Vencidos", linhas(grupos[0][1])), ("Compromissos do mês", linhas(do_mes))], "agenda")

    pedido = st.session_state.pop("abrir", None)
    if novo:
        janela("Novo prazo ou compromisso", editor, "prazos", None, {"responsavel_id": st.session_state.eu["id"]})
    elif pedido and pedido[0] in ("prazos", "casos"):
        janela(f"Editar · {rotulo(pedido[0], next(r for r in ler(pedido[0]) if r['id'] == pedido[1]))}",
               editor, *pedido)
