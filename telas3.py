"""Intimações, andamentos, calculadora, relatório financeiro e listas por ação."""
from datetime import date, datetime, timedelta
from urllib.parse import quote

import pandas as pd
import streamlit as st

import campos
import integracoes
import prazos
from base import (FUSO, br, conexao, editor, hoje, imprimir, janela, ler, limpar_cache, mostrar_erro, pode, rotulo,
                  salvar)
from regras import reais, so_documento, somar_meses

TRIBUNAIS = ["TJPE", "Outro (só feriados nacionais e os marcados como Todos)"]


def extras(tribunal):
    return {f["data"]: f["descricao"] for f in ler("feriados")
            if not f["arquivado"] and f["tribunal"] in ("Todos", tribunal)}


def calcular_formulario(prefixo, data_inicial=None):
    """Campos da calculadora; devolve (data final, dados usados)."""
    a, b = st.columns(2)
    origem = a.radio("A data informada é", ["Disponibilização no diário (DJEN)", "Ciência ou intimação"], key=f"{prefixo}_o")
    data = b.date_input("Data", data_inicial or hoje(), format="DD/MM/YYYY", key=f"{prefixo}_d")
    a, b, c = st.columns(3)
    dias = a.number_input("Prazo em dias", 1, 360, 15, key=f"{prefixo}_n")
    contagem = b.selectbox("Contagem", ["Dias úteis", "Dias corridos"], key=f"{prefixo}_c")
    tribunal = c.selectbox("Calendário", sorted({"TJPE", *(f["tribunal"] for f in ler("feriados"))} - {"Todos"})
                           + [TRIBUNAIS[1]], key=f"{prefixo}_t")
    uteis = contagem == "Dias úteis"
    recesso = st.checkbox("Suspender no recesso de 20/12 a 20/01", uteis, key=f"{prefixo}_r_{uteis}")
    r = prazos.calcular(data, int(dias), extras(tribunal), uteis, origem.startswith("Disp"), recesso)
    st.success(f'**Vencimento sugerido: {r["vencimento"]:%d/%m/%Y}**  \nPublicação: {r["publicacao"]:%d/%m/%Y} · '
               f'Início da contagem: {r["inicio"]:%d/%m/%Y}')
    feriados = [f"{d:%d/%m} {m}" for d, m in r["pulados"] if m != "fim de semana" and not m.startswith("recesso")]
    if feriados:
        st.caption("Feriados pulados: " + "; ".join(feriados))
    st.warning("Confira antes de confiar: a calculadora não conhece suspensões locais, indisponibilidade do sistema, "
               "prazo em dobro nem feriados que não estejam cadastrados.")
    return r, data


def calculadora():
    r, data = calcular_formulario("calc")
    if pode(campos.OPERACAO) and st.button("➕ Criar prazo com esta data", type="primary", key="criar_prazo"):
        janela("Novo prazo", editor, "prazos", None,
               {"data_final": r["vencimento"].isoformat(), "data_publicacao": r["publicacao"].isoformat(),
                "prazo_iniciado": r["inicio"].isoformat(), "responsavel_id": st.session_state.eu["id"]})


def abrir_intimacao(i):
    casos = {c["id"]: c for c in ler("casos")}
    st.caption(f'{br(i["data_disponibilizacao"])} · {i["tribunal"] or ""} · {i["orgao"] or ""} · {i["numero_processo"] or ""}')
    with st.container(height=220):
        st.text(i["texto"] or "Sem texto.")
    if (i["link"] or "").startswith("https://"):
        st.link_button("Abrir no tribunal", i["link"])
    lista = [None, *casos]
    caso = st.selectbox("Processo no sistema", lista, index=lista.index(i["caso_id"]) if i["caso_id"] in lista else 0,
                        format_func=lambda x: "—" if x is None else rotulo("casos", casos[x]), key=f'ic{i["id"]}')
    x, y = st.columns(2)
    if x.button("✔️ Marcar como lida", key=f'lida{i["id"]}', width="stretch"):
        if salvar("intimacoes", {"lida": True, "caso_id": caso}, i["id"]):
            st.rerun()
    y.download_button("🖨️ Imprimir (PDF)", _pdf_intimacao(i), f'intimacao_{i["id"]}.pdf', "application/pdf",
                      width="stretch", key=f'pi{i["id"]}')
    st.markdown("**Criar o prazo desta intimação**")
    r, _ = calcular_formulario(f'int{i["id"]}', date.fromisoformat(i["data_disponibilizacao"]))
    descricao = st.text_input("Descrição do prazo", f'{i["tipo"] or "Intimação"} - {i["numero_processo"] or ""}', key=f'ds{i["id"]}')
    if st.button("Criar prazo e marcar como lida", type="primary", key=f'cp{i["id"]}'):
        resp = casos.get(caso, {}).get("responsavel_id") or st.session_state.eu["id"]
        if salvar("prazos", {"descricao": descricao, "caso_id": caso, "data_final": r["vencimento"].isoformat(),
                             "data_publicacao": r["publicacao"].isoformat(), "prazo_iniciado": r["inicio"].isoformat(),
                             "orgao": i["orgao"], "responsavel_id": resp}) and salvar("intimacoes", {"lida": True, "caso_id": caso}, i["id"]):
            st.rerun()


def _pdf_intimacao(i):
    from impressao import pdf
    return pdf("Intimação", [(f'{br(i["data_disponibilizacao"])} · {i["tribunal"] or ""} · {i["numero_processo"] or ""}',
                              i["texto"] or "")])


def buscar_agora(dias):
    """Busca no DJEN a partir do computador de quem está usando o sistema."""
    perfis = [p for p in ler("perfis") if p["ativo"] and p.get("oab_numero") and p.get("oab_uf")]
    if not perfis:
        st.error("Cadastre o número e a UF da OAB em Usuários.")
        return
    inicio = (hoje() - timedelta(days=dias)).isoformat()
    existentes = {i["comunicacao_id"] for i in ler("intimacoes")}
    casos = {so_documento(c["numero_processo"]): c["id"] for c in ler("casos") if c["numero_processo"]}
    novas = {}
    try:
        for p in perfis:
            for i in integracoes.buscar_djen(p["oab_numero"], p["oab_uf"], inicio, hoje().isoformat()):
                if i["comunicacao_id"] not in existentes:
                    novas[i["comunicacao_id"]] = {**i, "advogado_id": p["id"],
                                                  "caso_id": casos.get(so_documento(i["numero_processo"]))}
        if novas:
            conexao().table("intimacoes").insert(list(novas.values())).execute()
    except Exception as e:
        st.error(f"Não foi possível consultar o diário agora ({type(e).__name__} {getattr(e, 'code', '')}). "
                 "O serviço pode estar fora do ar ou recusar acessos de fora do Brasil.")
        return
    limpar_cache()
    st.session_state.aviso = f"{len(novas)} intimação(ões) nova(s)."
    st.rerun()


def intimacoes():
    a, b, c = st.columns([2, 1.3, 1.5], vertical_alignment="bottom")
    so_novas = a.toggle("Só as não lidas", True)
    dias = b.number_input("Buscar últimos (dias)", 1, 60, 7)
    if c.button("🔄 Buscar agora", type="primary", width="stretch"):
        with st.spinner("Consultando o diário..."):
            buscar_agora(int(dias))
    casos = {x["id"]: x["titulo"] for x in ler("casos")}
    itens = sorted((i for i in ler("intimacoes") if not (so_novas and i["lida"])),
                   key=lambda i: i["data_disponibilizacao"], reverse=True)
    st.caption(f"{len(itens)} intimação(ões). O diário não traz todas as comunicações: continue conferindo os tribunais.")
    pedido = None
    for i in itens[:60]:
        texto = " · ".join(x for x in ("" if i["lida"] else "🔵", br(i["data_disponibilizacao"]), i["tribunal"],
                                       i["numero_processo"], casos.get(i["caso_id"]), i["tipo"]) if x)
        if st.button(texto, key=f'ev_int{i["id"]}', width="stretch"):
            st.session_state.intimacao = i["id"]
            pedido = i
    if itens:
        imprimir("Intimações", [("", pd.DataFrame([{"Data": br(i["data_disponibilizacao"]), "Tribunal": i["tribunal"],
                                                     "Processo": i["numero_processo"], "Caso": casos.get(i["caso_id"], ""),
                                                     "Tipo": i["tipo"], "Lida": i["lida"]} for i in itens]))], "intimacoes")
    if pedido:
        janela("Intimação", abrir_intimacao, pedido)


def andamentos_de(caso):
    movs = sorted((m for m in ler("andamentos") if m["caso_id"] == caso["id"]), key=lambda m: m["data_hora"], reverse=True)
    chave = st.secrets.get("DATAJUD_CHAVE") if _tem_segredos() else None
    if chave and pode(campos.OPERACAO) and caso["numero_processo"] and caso["sigilo"] == "Normal" and not caso["segredo_justica"]:
        if st.button("🔄 Atualizar andamentos"):
            try:
                achados = integracoes.buscar_datajud(caso["numero_processo"], chave)
                ja = {(datetime.fromisoformat(m["data_hora"]), m["nome"]) for m in movs}
                novos = [{**m, "caso_id": caso["id"]} for m in achados
                         if (datetime.fromisoformat(m["data_hora"].replace("Z", "+00:00")).astimezone(FUSO), m["nome"]) not in ja]
                if novos:
                    conexao().table("andamentos").insert(novos).execute()
                limpar_cache()
                st.session_state.aviso = f"{len(novos)} andamento(s) novo(s)."
                st.rerun()
            except Exception as e:
                mostrar_erro(e)
    elif not chave:
        st.caption("Busca automática desligada. Veja no LEIAME como ativar e a restrição de uso do DataJud.")
    if movs:
        st.dataframe(pd.DataFrame([{"Data": br(m["data_hora"]), "Andamento": m["nome"]} for m in movs]),
                     hide_index=True, width="stretch")
    else:
        st.caption("Nenhum andamento registrado.")


def _tem_segredos():
    try:
        return len(st.secrets) >= 0
    except Exception:
        return False


def whatsapp(pessoa, caso=None):
    """Abre o WhatsApp com a mensagem pronta; o envio é confirmado pela pessoa."""
    numero = "".join(c for c in (pessoa.get("whatsapp") or pessoa.get("telefone") or "") if c.isdigit())
    if not numero:
        st.caption("Sem telefone ou WhatsApp no cadastro.")
        return
    if len(numero) in (10, 11):
        numero = "55" + numero
    nome = pessoa["nome"].split()[0]
    assunto = f' sobre "{caso["titulo"]}"' if caso else ""
    fim = " Atenciosamente, Batista & Costa Advocacia."
    mensagens = {
        "Contato geral": f"Olá, {nome}! Precisamos falar com você{assunto}.",
        "Pedido de documentos": f"Olá, {nome}! Para dar andamento{assunto}, precisamos dos seguintes documentos: ",
        "Lembrete de audiência ou reunião": f"Olá, {nome}! Lembramos o compromisso{assunto} no dia __/__ às __h.",
        "Lembrete de pagamento": f"Olá, {nome}! Identificamos uma parcela em aberto. Pode nos confirmar o pagamento?",
    }
    tipo = st.selectbox("Mensagem", list(mensagens), key=f'wt{pessoa["id"]}')
    texto = st.text_area("Texto (pode editar)", mensagens[tipo] + fim, key=f'wm{pessoa["id"]}{tipo}')
    st.link_button("💬 Abrir no WhatsApp", f"https://wa.me/{numero}?text={quote(texto)}", type="primary")


def relatorio():
    meses = [somar_meses(hoje().replace(day=1), -i, 1) for i in range(24)]
    mes = st.selectbox("Mês", meses, format_func=lambda d: f"{d:%m/%Y}")
    fim = somar_meses(mes, 1, 1)
    nomes = {c["id"]: c["titulo"] for c in ler("casos")}
    parcelas = {p["id"]: p for p in ler("v_parcelas")}

    def no_mes(v):
        return bool(v) and mes.isoformat() <= v < fim.isoformat()

    receb = [p for p in ler("pagamentos") if not p["estornado"]
             and no_mes(datetime.fromisoformat(p["data_hora"]).astimezone(FUSO).date().isoformat())]
    desp = [d for d in ler("despesas") if not d["cancelada"] and d["natureza"] == "Despesa" and no_mes(d["data"])]
    atraso = [p for p in parcelas.values() if p["status"] == "Vencida"]
    total_r = sum(float(p["valor"]) for p in receb)
    pagas = sum(float(d["valor"]) for d in desp if d["pago_por"] != "Cliente")
    a, b, c, d = st.columns(4)
    a.metric("Recebido no mês", reais(total_r))
    b.metric("Despesas pagas pelo escritório", reais(pagas))
    c.metric("Recebido menos despesas", reais(total_r - pagas))
    d.metric("Vencido e não pago (hoje)", reais(sum(float(p["saldo"]) for p in atraso)))
    tabelas = {
        "Recebimentos": pd.DataFrame([{"Data": br(p["data_hora"]), "Caso": parcelas.get(p["parcela_id"], {}).get("caso", ""),
                                       "Forma": p["forma"] or "", "Valor (R$)": float(p["valor"])} for p in receb]),
        "Despesas": pd.DataFrame([{"Data": br(x["data"]), "Caso": nomes.get(x["caso_id"], ""), "Descrição": x["descricao"],
                                   "Pago por": x["pago_por"], "Valor (R$)": float(x["valor"])} for x in desp]),
        "Inadimplência": pd.DataFrame([{"Vencimento": br(p["vencimento"]), "Caso": p["caso"], "Parcela": p["referencia"] or "",
                                        "Saldo (R$)": float(p["saldo"])} for p in atraso]),
    }
    for nome, df in tabelas.items():
        st.subheader(nome)
        if df.empty:
            st.caption("Nada no período.")
        else:
            st.dataframe(df, hide_index=True, width="stretch")
    from impressao import excel
    resumo = f"Recebido: {reais(total_r)}\nDespesas do escritório: {reais(pagas)}\nResultado: {reais(total_r - pagas)}"
    x, y = st.columns(2)
    with x:
        imprimir(f"Relatório financeiro {mes:%m/%Y}", [("Resumo", resumo), *tabelas.items()], "relatorio")
    y.download_button("📊 Baixar em Excel", lambda: excel({k: (v if not v.empty else pd.DataFrame([{"Vazio": ""}]))
                                                           for k, v in tabelas.items()}),
                      f"financeiro_{mes:%Y_%m}.xlsx", key="xlsx")


def aplicar_lista(caso_id, area, responsavel):
    """Cria os documentos e tarefas da lista da área (sem repetir o que o caso já tem)."""
    itens = [x for x in ler("listas") if not x["arquivado"] and x["area"] in ("Todas", area)]
    docs = {d["descricao"] for d in ler("documentos") if d["caso_id"] == caso_id}
    tarefas = {p["descricao"] for p in ler("prazos") if p["caso_id"] == caso_id}
    novos_docs = [{"caso_id": caso_id, "descricao": x["descricao"], "pedido_em": hoje().isoformat(),
                   "prazo_entrega": (hoje() + timedelta(days=x["dias"])).isoformat()}
                  for x in itens if x["tipo"] == "Documento" and x["descricao"] not in docs]
    novas = [{"caso_id": caso_id, "tipo": "Tarefa", "descricao": x["descricao"],
              "data_final": (hoje() + timedelta(days=x["dias"])).isoformat(), "responsavel_id": responsavel}
             for x in itens if x["tipo"] == "Tarefa" and x["descricao"] not in tarefas]
    try:
        for tabela, linhas in (("documentos", novos_docs), ("prazos", novas)):
            if linhas:
                conexao().table(tabela).insert(linhas).execute()
    except Exception as e:
        mostrar_erro(e)
        return None
    limpar_cache()
    return len(novos_docs) + len(novas)
