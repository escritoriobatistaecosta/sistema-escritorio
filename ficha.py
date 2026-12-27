"""Ficha completa de um cliente ou processo, e a busca geral."""
import streamlit as st

import pandas as pd

import campos
import telas3
from base import br, conexao, editor, imprimir, janela, ler, limpar_cache, marcar, pode, quadro, rotulo, ver
from regras import reais, so_documento

PA = campos.PARCELAS + [("pago", "Pago (R$)", "numero"), ("saldo", "Saldo (R$)", "numero"), ("status", "Status", "texto")]


def abrir_ficha(tabela, id_):
    atual = st.session_state.get("pagina")
    if atual != "ficha":
        st.session_state.volta = atual
    st.session_state.ficha, st.session_state.pagina = (tabela, id_), "ficha"


def voltar():
    st.session_state.pagina = st.session_state.get("volta")


def lista(tabela, linhas, padroes, grava, vazio="Nada registrado."):
    """Uma lista dentro da ficha: botão de incluir já preenchido e clique para editar."""
    _, definicao, colunas, _ = campos.CADASTROS[tabela]
    if grava and st.button("➕ Incluir", key=f"mais_{tabela}"):
        st.session_state.incluir = (tabela, padroes)
    chave = f'ficha_{tabela}_{st.session_state.get(f"n_{tabela}", 0)}'
    linhas = [r for r in linhas if not r.get("arquivado")]
    quadro(linhas, colunas, definicao, vazio, chave, lambda: marcar(tabela, chave, [r["id"] for r in linhas]))


def anexos_de(entidade, registro):
    meus = [a for a in ler("anexos") if a["entidade"] == entidade and a["registro_id"] == registro and not a["arquivado"]]
    if not meus:
        st.caption("Nenhum arquivo. Para enviar, use o menu Anexos.")
    bucket = conexao().storage.from_("documentos")
    for a in meus:
        x, y = st.columns([4, 1])
        x.write(f'**{a["nome"]}** · {a["categoria"]} · {br(a["criado_em"])}')
        if y.button("Gerar link", key=f'fl{a["id"]}'):
            ver("anexos", a["id"], uma_vez=False)
            r = bucket.create_signed_url(a["caminho"], 60)
            y.link_button("Baixar (60 s)", r.get("signedURL") or r.get("signedUrl"))


def dados_em_colunas(pares):
    colunas = st.columns(3)
    for i, (nome, valor) in enumerate((n, v) for n, v in pares if v):
        colunas[i % 3].caption(nome)
        colunas[i % 3].text(valor)


def ficha():
    tabela, id_ = st.session_state.get("ficha") or (None, None)
    st.button("← Voltar", on_click=voltar, key="voltar")
    registro = next((r for r in ler(tabela) if r["id"] == id_), None) if tabela else None
    if not registro:
        st.info("Registro não encontrado ou sem acesso.")
        return
    ver(tabela, id_)
    operacao, dinheiro, interno = pode(campos.OPERACAO), pode(campos.DINHEIRO), pode(campos.TODOS)
    vinculos = [v for v in ler("vinculos") if not v["arquivado"]] if interno else []
    casos, pessoas = ler("casos"), {p["id"]: p for p in ler("pessoas")} if interno else {}
    a, b = st.columns([4, 1], vertical_alignment="center")
    a_titulo = registro["nome"] if tabela == "pessoas" else f'#{id_} {registro["titulo"]}'
    a.subheader(a_titulo)
    if operacao and b.button("✏️ Editar dados", key="editar_ficha", width="stretch"):
        st.session_state.abrir = (tabela, id_)
    perfis = {p["id"]: p["nome"] for p in ler("perfis")}
    secoes = {}

    if tabela == "pessoas":
        meus = [v for v in vinculos if v["pessoa_id"] == id_]
        fichas = {v["atendimento_id"] for v in meus} - {None}
        ids_casos = {v["caso_id"] for v in meus} - {None} | {c["id"] for c in casos if c["atendimento_id"] in fichas}
        meus_casos = [c for c in casos if c["id"] in ids_casos]
        dados_em_colunas([("CPF/CNPJ", registro["cpf_cnpj"]), ("Telefone", registro["telefone"]),
                          ("WhatsApp", registro["whatsapp"]), ("E-mail", registro["email"]),
                          ("Endereço", ", ".join(x for x in (registro["endereco"], registro["numero"], registro["bairro"]) if x)),
                          ("Cidade", " - ".join(x for x in (registro["cidade"], registro["estado"]) if x))])
        if {v["lado"] for v in meus} == {"Cliente", "Parte contrária"}:
            st.warning("Possível conflito de interesses: aparece como cliente e como parte contrária.")
        secoes["Processos e demandas"] = lambda: lista("casos", meus_casos, {"cliente": id_}, operacao)
        if operacao:
            secoes["Atendimentos"] = lambda: lista(
                "atendimentos", [x for x in ler("atendimentos") if x["id"] in fichas], {}, False,
                "Nenhum atendimento. Use o Cadastro rápido para abrir um.")
    else:
        ids_casos, fichas = {id_}, {registro["atendimento_id"]} - {None}
        clientes = [pessoas[v["pessoa_id"]] for v in vinculos if v["pessoa_id"] in pessoas and v["lado"] == "Cliente"
                    and (v["caso_id"] == id_ or v["atendimento_id"] in fichas)]
        dados_em_colunas([("Situação", registro["etapa"]), ("Processo", registro["numero_processo"]),
                          ("Responsável", perfis.get(registro["responsavel_id"])), ("Área", registro["area"]),
                          ("Tribunal/vara", " / ".join(x for x in (registro["tribunal"], registro["vara"]) if x)),
                          ("Próxima providência", registro["providencia"])])
        for p in {p["id"]: p for p in clientes}.values():
            st.button(f'👤 {p["nome"]} · {p["telefone"] or p["email"] or "sem contato"}', key=f'cli_{p["id"]}',
                      on_click=abrir_ficha, args=("pessoas", p["id"]))
        if interno:
            secoes["Participantes"] = lambda: lista("vinculos", [v for v in vinculos if v["caso_id"] == id_],
                                                    {"caso_id": id_}, operacao)

    def ligado(r):
        return r.get("caso_id") in ids_casos or r.get("atendimento_id") in fichas

    pessoa = {"pessoa_id": id_} if tabela == "pessoas" else {}
    caso = {"caso_id": id_} if tabela == "casos" else {}
    secoes["Prazos e agenda"] = lambda: lista(
        "prazos", [p for p in ler("prazos") if ligado(p)],
        {**caso, "responsavel_id": st.session_state.eu["id"]}, operacao)
    if operacao:
        secoes["Documentos"] = lambda: lista("documentos", [x for x in ler("documentos") if ligado(x)], caso, True)
        secoes["Comunicações"] = lambda: lista(
            "comunicacoes", [x for x in ler("comunicacoes") if ligado(x) or x["pessoa_id"] == pessoa.get("pessoa_id")],
            {**pessoa, **caso}, True)
    if dinheiro:
        def financeiro():
            parcelas = [p for p in ler("v_parcelas") if p["caso_id"] in ids_casos]
            x, y, z = st.columns(3)
            x.metric("Recebido", reais(sum(float(p["pago"]) for p in parcelas)))
            y.metric("Em aberto", reais(sum(float(p["saldo"]) for p in parcelas)))
            z.metric("Vencido", reais(sum(float(p["saldo"]) for p in parcelas if p["status"] == "Vencida")))
            st.markdown("**Contratos**")
            lista("contratos", [c for c in ler("contratos") if c["caso_id"] in ids_casos], caso, True)
            st.markdown("**Parcelas**")
            quadro(parcelas, ["caso", "referencia", "vencimento", "valor", "pago", "saldo", "status"], PA)
            st.markdown("**Despesas e adiantamentos**")
            lista("despesas", [d for d in ler("despesas") if d["caso_id"] in ids_casos], caso, True)
        secoes["Financeiro"] = financeiro
    secoes["Arquivos"] = lambda: anexos_de(tabela, id_)
    if tabela == "casos":
        secoes["Andamentos"] = lambda: telas3.andamentos_de(registro)
        if operacao and st.button("📋 Aplicar lista de documentos e tarefas da área", key="aplicar_lista"):
            n = telas3.aplicar_lista(id_, registro["area"], registro["responsavel_id"] or st.session_state.eu["id"])
            if n is not None:
                st.session_state.aviso = f"{n} item(ns) criado(s)."
                st.rerun()
        if interno and clientes:
            def mensagem():
                unicos = {p["id"]: p for p in clientes}
                escolhido = st.selectbox("Cliente", list(unicos), format_func=lambda i: unicos[i]["nome"], key="wcli")
                telas3.whatsapp(unicos[escolhido], registro)
            secoes["WhatsApp"] = mensagem
    else:
        secoes["WhatsApp"] = lambda: telas3.whatsapp(registro)

    # impressão da ficha: os mesmos dados que o perfil vê
    def tabela_de(nome, linhas):
        definicao = campos.CADASTROS[nome][1]
        nomes = {c[0]: c[1].replace(" *", "") for c in definicao if c[0]}
        tipos = {c[0]: c[2] for c in definicao if c[0]}

        def valor(k, v):
            if tipos[k] == "ref":
                mapa = {r["id"]: rotulo(next(c[3] for c in definicao if c[0] == k), r)
                        for r in ler(next(c[3] for c in definicao if c[0] == k))}
                return mapa.get(v, "")
            return br(v) if tipos[k] in ("data", "datahora") else v
        colunas = campos.CADASTROS[nome][2]
        return pd.DataFrame([{nomes[k]: valor(k, r.get(k)) for k in colunas} for r in linhas])

    dados = "\n".join(f'{c[1].replace(" *", "")}: {registro.get(c[0])}' for c in campos.CADASTROS[tabela][1]
                      if c[0] and c[2] not in ("ref", "sim", "data", "datahora", "multi") and registro.get(c[0]))
    partes = [("Dados", dados),
              ("Prazos e agenda", tabela_de("prazos", [p for p in ler("prazos") if ligado(p)]))]
    if tabela == "pessoas":
        partes.insert(1, ("Processos e demandas", tabela_de("casos", meus_casos)))
    if operacao:
        partes.append(("Documentos", tabela_de("documentos", [x for x in ler("documentos") if ligado(x) and not x["arquivado"]])))
    if dinheiro:
        ps = [p for p in ler("v_parcelas") if p["caso_id"] in ids_casos]
        partes.append(("Parcelas", pd.DataFrame([{"Caso": p["caso"], "Vencimento": br(p["vencimento"]), "Valor": reais(p["valor"]),
                                                  "Saldo": reais(p["saldo"]), "Situação": p["status"]} for p in ps])))
    imprimir(a_titulo, partes, f"ficha_{tabela}_{id_}")

    for aba, funcao in zip(st.tabs(list(secoes)), secoes.values()):
        with aba:
            funcao()

    pedido, incluir = st.session_state.pop("abrir", None), st.session_state.pop("incluir", None)
    if incluir:
        janela(f"Novo · {campos.CADASTROS[incluir[0]][0]}", editor, incluir[0], None, incluir[1])
    elif pedido:
        janela(f"Editar · {campos.CADASTROS[pedido[0]][0]}", editor, *pedido)


def buscar_tudo(termo):
    """Procura em tudo o que o perfil pode ver."""
    t, doc = termo.lower().strip(), so_documento(termo)
    achados = {}
    alvos = [("Clientes e partes", "pessoas", campos.TODOS), ("Demandas e processos", "casos", campos.LEITORES),
             ("Atendimentos", "atendimentos", campos.OPERACAO), ("Prazos e agenda", "prazos", campos.LEITORES),
             ("Documentos", "documentos", campos.OPERACAO)]
    ignorar = {"criado_por", "criado_em", "id"}
    for titulo, tabela, perfis in alvos:
        if not pode(perfis):
            continue
        linhas = [r for r in ler(tabela) if not r.get("arquivado") and (
            any(t in str(v).lower() for k, v in r.items() if k not in ignorar and v is not None and not k.endswith("_id"))
            or (len(doc) >= 8 and any(doc in so_documento(str(r.get(k) or "")) for k in
                                      ("cpf_cnpj", "numero_processo", "telefone", "whatsapp"))))]
        if linhas:
            achados[titulo] = (tabela, linhas)
    return achados


def busca():
    termo = st.session_state.get("termo", "")
    if len(termo.strip()) < 2:
        st.info("Digite pelo menos 2 caracteres na busca, no alto do menu.")
        return
    achados = buscar_tudo(termo)
    st.caption(f"Resultados para “{termo}”")
    if not achados:
        st.info("Nada encontrado.")
    for titulo, (tabela, linhas) in achados.items():
        st.subheader(f"{titulo} ({len(linhas)})")
        for r in linhas[:20]:
            texto = r["nome"] + (f' · {r["cpf_cnpj"]}' if r.get("cpf_cnpj") else "") if tabela == "pessoas" else rotulo(tabela, r)
            if tabela in ("pessoas", "casos") and pode(campos.TODOS):
                st.button(texto, key=f'r_{tabela}_{r["id"]}', on_click=abrir_ficha, args=(tabela, r["id"]), width="stretch")
            else:
                st.button(texto, key=f'r_{tabela}_{r["id"]}', width="stretch", disabled=not pode(campos.OPERACAO),
                          on_click=lambda t=tabela, i=r["id"]: st.session_state.update(abrir=(t, i)))
        if len(linhas) > 20:
            st.caption("Mostrando os 20 primeiros; refine a busca.")
    pedido = st.session_state.pop("abrir", None)
    if pedido:
        janela(f"Editar · {campos.CADASTROS[pedido[0]][0]}", editor, *pedido)
