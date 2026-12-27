"""Telas especiais: painel, abas, cadastro rápido, financeiro, anexos, impressos e administração."""
import json
import uuid
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

import campos
import contas
import impressos
import modelos
import preenchimento
from base import FUSO, br, conexao, hoje, imprimir, janela, ler, limpar_cache, mostrar_erro, pode, quadro, rotulo, salvar, ver
from regras import classificar, fechamento, gerar_parcelas, reais, so_documento, somar_meses

FINAIS_ATENDIMENTO = ("Convertido em contrato", "Não contratado", "Encerrado")
CASOS_ENCERRADOS = ("Arquivado", "Encerrado", "Cancelado ou não recomendado")


def carregar():
    """Lê só o que o perfil pode ver."""
    operacao, dinheiro = pode(campos.OPERACAO), pode(campos.DINHEIRO)
    interno = pode(campos.TODOS)
    d = {t: [] for t in ("atendimentos", "documentos", "comunicacoes", "contratos", "v_parcelas", "despesas",
                         "pagamentos", "pessoas", "vinculos")}
    d["casos"], d["prazos"] = ler("casos"), ler("prazos")
    for tabela, permitido in (("atendimentos", operacao), ("documentos", operacao), ("comunicacoes", operacao),
                              ("contratos", dinheiro), ("v_parcelas", dinheiro), ("despesas", dinheiro),
                              ("pagamentos", dinheiro), ("pessoas", interno), ("vinculos", interno)):
        if permitido:
            d[tabela] = ler(tabela)
    return d


def clientes_do_caso(d, caso):
    pessoas = {p["id"]: p for p in d["pessoas"]}
    ids = [v["pessoa_id"] for v in d["vinculos"] if not v["arquivado"] and v["lado"] == "Cliente" and (
        v["caso_id"] == caso["id"] or (caso.get("atendimento_id") and v["atendimento_id"] == caso["atendimento_id"]))]
    return [pessoas[i] for i in dict.fromkeys(ids) if i in pessoas]


def conflitos(d):
    lados = {}
    for v in d["vinculos"]:
        if not v["arquivado"]:
            lados.setdefault(v["pessoa_id"], set()).add(v["lado"])
    return [p for p in d["pessoas"] if len(lados.get(p["id"], ())) == 2]


def painel():
    d = carregar()
    a, b = st.columns(2)
    inicio = a.date_input("Período: de", hoje().replace(day=1), format="DD/MM/YYYY")
    fim = b.date_input("até", hoje(), format="DD/MM/YYYY")
    with st.expander("Ajustar prazos do painel"):
        dias = st.slider("“Próximos” = quantos dias", 1, 60, 7)
        parado = st.slider("Sem movimentação ou contato há mais de (dias)", 7, 180, 30)
    h, ate, corte = hoje().isoformat(), (hoje() + timedelta(days=dias)).isoformat(), (hoje() - timedelta(days=parado)).isoformat()
    ini, f = inicio.isoformat(), fim.isoformat()

    def local(v):
        return datetime.fromisoformat(v).astimezone(FUSO).date().isoformat() if v else ""

    casos = [c for c in d["casos"] if not c["arquivado"]]
    ativos = [c for c in casos if c["etapa"] not in CASOS_ENCERRADOS]
    pendentes = [p for p in d["prazos"] if p["status"] == "Pendente" and p["data_final"]]
    itens = {}  # indicador -> (linhas, colunas, definição)

    def add(nome, linhas, colunas, definicao):
        itens[nome] = (linhas, colunas, definicao)

    A, C, P = campos.ATENDIMENTOS, campos.CASOS, campos.PRAZOS
    if pode(campos.OPERACAO):
        ats = [x for x in d["atendimentos"] if not x["arquivado"]]
        add("Atendimentos novos no período", [x for x in ats if ini <= local(x["data_hora"]) <= f], ["data_hora", "resumo", "status"], A)
        add("Atendimentos aguardando retorno", [x for x in ats if x["data_retorno"] and x["status"] not in FINAIS_ATENDIMENTO],
            ["data_retorno", "resumo", "advogado_id"], A)
    if pode(campos.DINHEIRO):
        assinados = {c["caso_id"] for c in d["contratos"] if c["situacao"] in ("Assinado pelo cliente", "Assinado por todos")}
        add("Demandas sem contrato assinado", [c for c in ativos if c["id"] not in assinados], ["titulo", "etapa"], C)
    if pode(campos.OPERACAO):
        add("Demandas aguardando documentos",
            [c for c in ativos if not c["numero_processo"] and classificar(c, d["documentos"], [], [])["faltantes"]],
            ["titulo", "data_prevista"], C)
    add("Demandas prontas para protocolo",
        [c for c in ativos if not c["numero_processo"] and "Pronto para protocolo" in c["preparacao"]], ["titulo", "data_limite"], C)
    add("Processos protocolados no período", [c for c in casos if c["data_protocolo"] and ini <= c["data_protocolo"] <= f],
        ["titulo", "numero_processo", "data_protocolo"], C)
    add("Prazos vencidos", [p for p in pendentes if p["data_final"] < h], ["data_final", "tipo", "descricao", "caso_id"], P)
    add("Prazos para os próximos dias", [p for p in pendentes if h <= p["data_final"] <= ate and p["tipo"] != "Audiência"],
        ["data_final", "tipo", "descricao", "caso_id"], P)
    add("Audiências próximas", [p for p in pendentes if h <= p["data_final"] <= ate and p["tipo"] == "Audiência"],
        ["data_final", "hora", "descricao", "caso_id"], P)
    add("Tarefas e prazos sem responsável", [p for p in d["prazos"] if p["status"] == "Pendente" and not p["responsavel_id"]],
        ["data_final", "tipo", "descricao"], P)
    add("Limite de protocolo vencido ou próximo",
        [c for c in ativos if not c["numero_processo"] and c["data_limite"] and local(c["data_limite"]) <= ate],
        ["titulo", "data_limite", "pendencia_protocolo"], C)

    mexidos = {p["caso_id"] for p in d["prazos"]
               if (p["data_publicacao"] or p["data_ciencia"] or p["concluido_em"] or p["criado_em"][:10]) >= corte}
    add("Processos sem movimentação recente",
        [c for c in ativos if c["numero_processo"] and c["id"] not in mexidos and c["data_protocolo"] < corte],
        ["titulo", "numero_processo", "etapa"], C)
    if pode(campos.OPERACAO):
        contatados = {x["pessoa_id"] for x in d["comunicacoes"] if not x["arquivado"] and local(x["data_hora"]) >= corte}
        clientes = {v["pessoa_id"] for v in d["vinculos"] if v["lado"] == "Cliente" and not v["arquivado"]}
        add("Clientes sem contato atualizado",
            [p for p in d["pessoas"] if p["id"] in clientes and p["id"] not in contatados and not p["arquivado"]],
            ["nome", "telefone"], campos.PESSOAS)
        add("Documentos faltantes com prazo vencido",
            [x for x in d["documentos"] if x["situacao"] == "Faltante" and not x["arquivado"] and (x["prazo_entrega"] or "9") < h],
            ["descricao", "prazo_entrega", "caso_id"], campos.DOCUMENTOS)
    if pode(campos.DINHEIRO):
        parcelas = d["v_parcelas"]
        PA = campos.PARCELAS + [("caso", "Caso", "texto"), ("saldo", "Saldo (R$)", "numero")]
        colunas = ["caso", "referencia", "vencimento", "saldo"]
        add("Parcelas a vencer", [p for p in parcelas if p["saldo"] > 0 and h <= p["vencimento"] <= ate], colunas, PA)
        add("Parcelas vencidas", [p for p in parcelas if p["status"] == "Vencida"], colunas, PA)
        add("Adiantamentos sem prestação de contas",
            [x for x in d["despesas"] if x["natureza"] == "Adiantamento do cliente" and x["exige_contas"]
             and not x["prestado_contas"] and not x["cancelada"]], ["data", "caso_id", "descricao", "valor"], campos.DESPESAS)
        recebido = sum(float(p["valor"]) for p in d["pagamentos"] if not p["estornado"] and ini <= local(p["data_hora"]) <= f)
        a, b, c = st.columns(3)
        a.metric("Recebido no período", reais(recebido))
        b.metric("Em aberto", reais(sum(float(p["saldo"]) for p in parcelas)))
        c.metric("Vencido", reais(sum(float(p["saldo"]) for p in parcelas if p["status"] == "Vencida")))
    imprimir("Painel do escritório", [(f"Período: {br(ini)} a {br(f)}", pd.DataFrame(
        [{"Indicador": n, "Quantidade": len(v[0])} for n, v in itens.items()]))], "painel")
    colunas = st.columns(3)
    for i, (nome, (linhas, _, _)) in enumerate(itens.items()):
        colunas[i % 3].metric(nome, len(linhas))
    for p in conflitos(d):
        st.warning(f"Possível conflito de interesses: {p['nome']} aparece como cliente e como parte contrária.")
    st.subheader("Detalhes")
    for nome, (linhas, cols, definicao) in itens.items():
        if linhas:
            with st.expander(f"{nome} ({len(linhas)})", expanded=nome == "Prazos vencidos"):
                quadro(linhas, cols, definicao)


def abas():
    d = carregar()
    ver("casos", "abas")
    perfis = {p["id"]: p["nome"] for p in ler("perfis")}
    ve_fin, ve_doc = pode(campos.DINHEIRO), pode(campos.OPERACAO)

    linhas = []
    for c in (x for x in d["casos"] if not x["arquivado"]):
        s = classificar(c, d["documentos"], d["v_parcelas"], d["contratos"])
        clientes = clientes_do_caso(d, c)
        contratos = [k for k in d["contratos"] if k["caso_id"] == c["id"]]
        proximos = sorted(p["data_final"] for p in d["prazos"]
                          if p["caso_id"] == c["id"] and p["status"] == "Pendente" and p["data_final"])
        parcelas = [p for p in d["v_parcelas"] if p["caso_id"] == c["id"]]
        situacao = "Em atraso" if any(p["status"] == "Vencida" for p in parcelas) else "Pendente" if s["motivos"] else "Regular"
        docs = [x for x in d["documentos"] if x["situacao"] == "Faltante" and x["caso_id"] == c["id"]]
        linhas.append({
            "c": c, "s": s, "clientes": clientes, "contratos": contratos, "situacao": situacao,
            "base": {"Nº": c["id"], "Cliente": ", ".join(p["nome"] for p in clientes), "Caso": c["titulo"],
                     "Responsável": perfis.get(c["responsavel_id"], "")},
            "extra": {
                "Processo": c["numero_processo"] or "", "Protocolado?": "Sim" if s["protocolado"] else "Não",
                "Medida pretendida": c["medida"] or "", "Data do protocolo": br(c["data_protocolo"]),
                "Tribunal/vara": " / ".join(x for x in (c["tribunal"], c["vara"]) if x), "Fase atual": c["etapa"],
                "Próximo prazo": br(proximos[0]) if proximos else "",
                "Documento faltante": ", ".join(s["faltantes"]),
                "Data da solicitação": br(min((x["pedido_em"] for x in docs if x["pedido_em"]), default=None)),
                "Prazo para entrega": br(min((x["prazo_entrega"] for x in docs if x["prazo_entrega"]), default=None)),
                "Documentos completos?": "Não" if s["faltantes"] else "Sim",
                "Tipo de honorário": ", ".join(k["modalidade"] for k in contratos),
                "Contrato assinado?": "Sim" if contratos and all(k["situacao"].startswith("Assinado") for k in contratos) else "Não",
                "Valor contratado": reais(sum(float(k["valor_fixo"]) for k in contratos)),
                "Valor recebido": reais(sum(float(p["pago"]) for p in parcelas)),
                "Valor em aberto": reais(s["em_aberto"]), "Vencimento": br(s["vencimento"]),
                "Pendência financeira": ", ".join(s["motivos"]), "Situação financeira": situacao,
                "Última cobrança": br(max((k["ultima_cobranca"] for k in contratos if k["ultima_cobranca"]), default=None)),
                "Próxima providência": c["providencia"] or "", "Data prevista para protocolo": br(c["data_prevista"]),
            }})

    with st.expander("Filtros gerais"):
        a, b, c3 = st.columns(3)
        f_cliente = a.text_input("Cliente ou CPF/CNPJ").lower()
        f_adv = b.multiselect("Advogado responsável", sorted(set(perfis.values())))
        f_area = c3.multiselect("Área do Direito", campos.AREAS)
        f_cidade = a.text_input("Cidade").lower()
        f_contrato = b.multiselect("Status do contrato", campos.CONTRATOS[3][3]) if ve_fin else []
        f_fin = c3.multiselect("Situação financeira", ["Regular", "Pendente", "Em atraso"]) if ve_fin else []
        f_pend = a.multiselect("Tipo de pendência", ["Documental", "Financeira", "Sem pendência"])
        f_prio = b.multiselect("Prioridade", campos.PRIORIDADES)
        f_datas = c3.date_input("Cadastrado entre", [], format="DD/MM/YYYY")

    def passa(x):
        c, s = x["c"], x["s"]
        doc = so_documento(f_cliente)
        if f_cliente and not any(f_cliente in p["nome"].lower() or (len(doc) >= 3 and doc in so_documento(p["cpf_cnpj"]))
                                 for p in x["clientes"]):
            return False
        tipos = {t for t, tem in (("Documental", s["faltantes"]), ("Financeira", s["motivos"])) if tem} or {"Sem pendência"}
        data = c["criado_em"][:10]
        return ((not f_adv or perfis.get(c["responsavel_id"]) in f_adv)
                and (not f_area or c["area"] in f_area)
                and (not f_cidade or any(f_cidade in (p["cidade"] or "").lower() for p in x["clientes"]))
                and (not f_contrato or any(k["situacao"] in f_contrato for k in x["contratos"]))
                and (not f_fin or x["situacao"] in f_fin)
                and (not f_pend or tipos & set(f_pend))
                and (not f_prio or c["prioridade"] in f_prio)
                and (len(f_datas) != 2 or f_datas[0].isoformat() <= data <= f_datas[1].isoformat()))

    linhas = [x for x in linhas if passa(x)]

    def tabela(itens, colunas):
        st.caption(f"{len(itens)} registro(s)")
        if itens:
            df = pd.DataFrame([{**x["base"], **{k: x["extra"][k] for k in colunas}} for x in itens])
            st.dataframe(df, hide_index=True, width="stretch")
            chave = "abas_" + str(abs(hash(tuple(colunas))))
            imprimir("Abas de processos", [("", df)], chave)

    nomes = []
    if ve_doc:
        nomes.append("1. Atendimentos concluídos")
    if ve_fin:
        nomes += ["2. Com pendência financeira", "3. Sem pendência financeira"]
    nomes += ["4. Não protocolados", "5. Protocolados"]
    guia = dict(zip(nomes, st.tabs(nomes)))
    abertos = [x for x in linhas if not x["s"]["protocolado"]]
    if ve_doc:
        with guia["1. Atendimentos concluídos"]:
            nomes_clientes = {p["id"]: p["nome"] for p in d["pessoas"]}
            fichas = []
            for a in (x for x in d["atendimentos"] if x["status"] in FINAIS_ATENDIMENTO and not x["arquivado"]):
                clientes = [nomes_clientes.get(v["pessoa_id"], "") for v in d["vinculos"]
                            if v["atendimento_id"] == a["id"] and v["lado"] == "Cliente" and not v["arquivado"]]
                meus = [c["id"] for c in d["casos"] if c["atendimento_id"] == a["id"]]
                contratos = [k["situacao"] for k in d["contratos"] if k["caso_id"] in meus]
                fichas.append({"Nº da ficha": a["id"], "Data": br(a["data_hora"]), "Cliente": ", ".join(clientes),
                               "Área": ", ".join(a["areas"]), "Resumo do pedido": a["resumo"] or a["objetivo"] or "",
                               "Declaração de veracidade": ", ".join(a["declaracao_status"]),
                               "Contrato": ", ".join(contratos), "Próxima classificação": a["classificacao"],
                               "Responsável": perfis.get(a["advogado_id"], "")})
            st.caption(f"{len(fichas)} ficha(s)")
            if fichas:
                st.dataframe(pd.DataFrame(fichas), hide_index=True, width="stretch")
    if ve_fin:
        with guia["2. Com pendência financeira"]:
            tabela([x for x in linhas if x["s"]["motivos"]], ["Processo", "Protocolado?", "Tipo de honorário", "Valor em aberto",
                   "Vencimento", "Pendência financeira", "Última cobrança", "Situação financeira"])
        with guia["3. Sem pendência financeira"]:
            tabela([x for x in linhas if not x["s"]["motivos"]], ["Processo", "Protocolado?", "Tipo de honorário",
                   "Valor contratado", "Valor recebido", "Situação financeira"])
    with guia["4. Não protocolados"]:
        docs = [x for x in abertos if x["s"]["faltantes"]]
        fin = [x for x in abertos if x["s"]["motivos"]]
        sub = {"Todos": (abertos, ["Medida pretendida", "Próxima providência", "Data prevista para protocolo"])}
        if ve_doc:
            sub["4.1 Pendência documental"] = (docs, ["Medida pretendida", "Documento faltante", "Data da solicitação",
                                                      "Prazo para entrega"] + (["Situação financeira"] if ve_fin else []) + ["Data prevista para protocolo"])
        if ve_fin:
            sub["4.2 Pendência financeira"] = (fin, ["Medida pretendida", "Pendência financeira", "Valor em aberto", "Vencimento",
                                                     "Contrato assinado?", "Documentos completos?", "Data prevista para protocolo"])
        if ve_doc and ve_fin:
            sub["4.3 Documental e financeira"] = ([x for x in docs if x in fin], ["Documento faltante", "Valor em aberto",
                                                  "Pendência financeira", "Próxima providência", "Data prevista para protocolo"])
        for aba, (itens, cols) in zip(st.tabs(list(sub)), sub.values()):
            with aba:
                tabela(itens, cols)
    with guia["5. Protocolados"]:
        h = hoje().isoformat()
        sete = (hoje() + timedelta(days=7)).isoformat()
        corte = (hoje() - timedelta(days=30)).isoformat()

        def prazos_de(x):
            return [p for p in d["prazos"] if p["caso_id"] == x["c"]["id"]]

        def pend(x, ini, fim, tipo=None):
            return any(p["status"] == "Pendente" and p["data_final"] and ini <= p["data_final"] <= fim
                       and (tipo is None or p["tipo"] == tipo) for p in prazos_de(x))

        opcoes = {
            "Todos": lambda x: True,
            "Prazo próximo (7 dias)": lambda x: pend(x, h, sete),
            "Prazo vencido": lambda x: pend(x, "0000", (hoje() - timedelta(days=1)).isoformat()),
            "Sem movimentação recente (30 dias)": lambda x: not any(
                (p["data_publicacao"] or p["data_ciencia"] or p["criado_em"][:10]) >= corte for p in prazos_de(x)),
            "Com documentos faltantes": lambda x: bool(x["s"]["faltantes"]),
            "Com pendência financeira": lambda x: bool(x["s"]["motivos"]),
            "Sem pendência financeira": lambda x: not x["s"]["motivos"],
            "Aguardando audiência": lambda x: pend(x, h, "9999", "Audiência") or x["c"]["etapa"] == "Audiência designada",
            "Suspensos ou arquivados": lambda x: x["c"]["etapa"] in ("Suspenso", "Arquivado"),
        }
        escolha = st.selectbox("Filtro", list(opcoes))
        tabela([x for x in linhas if x["s"]["protocolado"] and opcoes[escolha](x)],
               ["Processo", "Data do protocolo", "Tribunal/vara", "Fase atual", "Próximo prazo"]
               + (["Situação financeira"] if ve_fin else []) + (["Documento faltante"] if ve_doc else []))
    with st.expander("Histórico de transferências entre abas"):
        T = [("caso_id", "Caso", "ref", "casos"), ("de", "De", "texto"), ("para", "Para", "texto"),
             ("motivo", "Motivo", "texto"), ("usuario", "Usuário", "ref", "perfis"), ("quando", "Data", "datahora")]
        quadro(ler("transferencias"), [t[0] for t in T], T)


def cadastro_rapido():
    st.caption("Campos mínimos do primeiro contato. O restante fica pendente até ser completado.")
    versao = st.session_state.get("versao", 0)
    pessoas = {p["id"]: p for p in ler("pessoas") if not p["arquivado"]}
    perfis = {p["id"]: p["nome"] for p in ler("perfis") if p["ativo"]}
    existente = st.selectbox("Cliente já cadastrado? (pesquise antes de criar outro)", [None, *pessoas], key=f"r{versao}",
                             format_func=lambda i: "➕ Cliente novo" if i is None else rotulo("pessoas", pessoas[i]))
    with st.form(f"rapido{versao}"):
        d = {"pessoa_id": existente}
        if existente is None:
            d["nome"] = st.text_input("Nome do cliente *").strip()
            d["cpf_cnpj"] = st.text_input("CPF ou CNPJ (se disponível)").strip()
            d["telefone"] = st.text_input("Telefone").strip()
            d["email"] = st.text_input("E-mail").strip()
        d["resumo"] = st.text_area("Resumo do problema *").strip()
        d["area"] = st.selectbox("Área do Direito *", campos.AREAS)
        d["existe_prazo"] = st.text_input("Existe prazo? Qual? *").strip()
        d["contraria"] = st.text_input("Nome da parte contrária (se conhecido)").strip()
        d["advogado_id"] = st.selectbox("Responsável pelo atendimento *", list(perfis), format_func=perfis.get)
        retorno = st.date_input("Data do retorno *", hoje() + timedelta(days=2), format="DD/MM/YYYY")
        d["status"] = st.selectbox("Status *", campos.STATUS_ATENDIMENTO[:3])
        d["prioridade"] = st.selectbox("Prioridade", campos.PRIORIDADES)
        if st.form_submit_button("Registrar atendimento", type="primary"):
            d, erro = preenchimento.arrumar(d)
            if erro:
                st.error(erro)
                return
            falta = [n for n, v in (("nome", d.get("nome") if existente is None else True),
                                    ("telefone ou e-mail", d.get("telefone") or d.get("email") if existente is None else True),
                                    ("resumo", d["resumo"]), ("prazo (escreva “não” se não houver)", d["existe_prazo"]),
                                    ("data do retorno", retorno)) if not v]
            if falta:
                st.error("Preencha: " + ", ".join(falta) + ".")
                return
            d["data_retorno"] = retorno.isoformat()
            try:
                ficha = conexao().rpc("cadastro_rapido", {"dados": d}).execute().data
            except Exception as e:
                mostrar_erro(e)
                return
            limpar_cache()
            st.session_state.aviso = f"Atendimento registrado: ficha #{ficha}."
            st.session_state.versao = versao + 1
            st.rerun()


def escolher_contrato():
    contratos = {c["id"]: c for c in ler("contratos")}
    if not contratos:
        st.info("Cadastre um contrato primeiro.")
        return None
    return contratos[st.selectbox("Contrato", list(contratos), format_func=lambda i: rotulo("contratos", contratos[i]))]


def parcelamento():
    k = escolher_contrato()
    if not k:
        return
    cid = k["id"]
    ativas = [p for p in ler("parcelas") if p["contrato_id"] == cid and p["situacao"] == "Ativa"]
    fixo, exito = st.tabs(["Valor fixo, entrada e mensalidade", "Percentual de êxito"])
    with fixo:
        if any(p["tipo"] in ("Entrada", "Parcela") for p in ativas):
            st.warning("Este contrato já tem parcelas. Ajuste-as na tela Parcelas (marque como renegociada ou cancelada).")
        else:
            entrada = st.number_input("Entrada (R$)", 0.0, value=float(k["entrada"]), key=f"e{cid}")
            venc_entrada = st.date_input("Vencimento da entrada", hoje(), format="DD/MM/YYYY", key=f"ve{cid}")
            total = st.number_input("Restante a parcelar (R$)", 0.0, value=max(float(k["valor_fixo"]) - entrada, 0.0), key=f"t{cid}{entrada}")
            n = st.number_input("Quantidade de parcelas", 1, 120, 1, key=f"n{cid}")
            per = st.selectbox("Periodicidade", ["Mensal", "Quinzenal", "Semanal"], key=f"p{cid}")
            primeiro = st.date_input("Primeiro vencimento", somar_meses(hoje(), 1, k["dia_vencimento"]), format="DD/MM/YYYY", key=f"v{cid}")
            previa = gerar_parcelas(total, int(n), primeiro, per)
            if entrada > 0:
                previa.insert(0, {"numero": 0, "tipo": "Entrada", "referencia": "Entrada",
                                  "vencimento": venc_entrada.isoformat(), "valor": entrada})
            st.dataframe(pd.DataFrame(previa), hide_index=True)
            if st.button("Gravar parcelas", type="primary", disabled=not previa):
                try:
                    conexao().table("parcelas").insert([{**p, "contrato_id": cid} for p in previa]).execute()
                    limpar_cache()
                    st.session_state.aviso = "Parcelas geradas."
                    st.rerun()
                except Exception as e:
                    mostrar_erro(e)
    with exito:
        base = st.number_input("Valor efetivamente recebido pelo cliente (R$)", 0.0, key=f"b{cid}")
        valor = round(base * float(k["percentual"]) / 100, 2)
        st.metric(f'{k["percentual"]}% de {reais(base)}', reais(valor))
        venc = st.date_input("Vencimento", hoje(), format="DD/MM/YYYY", key=f"x{cid}")
        st.caption("Resultado parcelado: lance um recebimento de cada vez; cada um gera a sua parcela.")
        if st.button("Lançar parcela de êxito", disabled=valor <= 0):
            n = 1 + sum(p["tipo"] == "Percentual de êxito" for p in ativas)
            dados = {"contrato_id": cid, "numero": n, "tipo": "Percentual de êxito", "vencimento": venc.isoformat(),
                     "valor": valor, "referencia": f"Êxito {n} sobre {reais(base)}"}
            anterior = sum(float(p["valor"]) for p in ativas if p["tipo"] == "Percentual de êxito")
            acumulado = base + (anterior * 100 / float(k["percentual"]) if anterior else 0)
            if salvar("parcelas", dados) and salvar("contratos", {"valor_base_recebido": round(acumulado, 2)}, cid):
                st.rerun()


def fechamento_financeiro():
    k = escolher_contrato()
    if not k:
        return
    quadro_fin = fechamento(k, ler("v_parcelas"), ler("despesas"))
    st.write(f'**Situação:** {k["situacao_financeira"]} · **Modalidade:** {k["modalidade"]} · '
             f'**Última cobrança:** {br(k["ultima_cobranca"]) or "nenhuma"}')
    st.dataframe(pd.DataFrame([{"Item": i, "Valor": reais(v)} for i, v in quadro_fin.items()]), hide_index=True, width="stretch")
    imprimir(f'Fechamento financeiro - contrato #{k["id"]}',
             [("", pd.DataFrame([{"Item": i, "Valor": reais(v)} for i, v in quadro_fin.items()]))], f'fechamento{k["id"]}')
    st.subheader("Controle de parcelas")
    PA = campos.PARCELAS + [("pago", "Pago (R$)", "numero"), ("saldo", "Saldo (R$)", "numero"), ("status", "Status", "texto")]
    quadro([p for p in ler("v_parcelas") if p["contrato_id"] == k["id"]],
           ["numero", "referencia", "vencimento", "valor", "pago", "saldo", "status"], PA)


def anexos():
    nomes = {"documentos": "Documento", "atendimentos": "Atendimento", "casos": "Demanda ou processo", "pessoas": "Pessoa",
             "prazos": "Prazo ou compromisso", "comunicacoes": "Comunicação", "contratos": "Contrato",
             "pagamentos": "Pagamento", "despesas": "Despesa"}
    permitidas = [t for t in nomes if pode(campos.CADASTROS[t][3])]
    entidade = st.selectbox("Anexar a", permitidas, format_func=nomes.get)
    registros = {r["id"]: r for r in ler(entidade)}
    if not registros:
        st.info("Cadastre o registro primeiro.")
        return
    rid = st.selectbox("Registro", list(registros), format_func=lambda i: rotulo(entidade, registros[i]))
    bucket = conexao().storage.from_("documentos")
    meus = [a for a in ler("anexos") if a["entidade"] == entidade and a["registro_id"] == rid and not a["arquivado"]]
    for a in meus:
        c1, c2, c3 = st.columns([3, 1, 1])
        c1.write(f'**{a["nome"]}** · {a["categoria"]} · {br(a["criado_em"])}' + (" · 🔒" if a["sigilo"] == "Restrito" else ""))
        if c2.button("Gerar link", key=f'l{a["id"]}'):
            ver("anexos", a["id"], uma_vez=False)
            r = bucket.create_signed_url(a["caminho"], 60)
            c2.link_button("Baixar (60 s)", r.get("signedURL") or r.get("signedUrl"))
        if c3.button("Arquivar", key=f'a{a["id"]}') and salvar("anexos", {"arquivado": True}, a["id"]):
            st.rerun()
    if st.button("➕ Anexar arquivo", type="primary"):
        janela("Anexar arquivo", enviar_anexo, entidade, rid)


def enviar_anexo(entidade, rid):
    bucket = conexao().storage.from_("documentos")
    versao = st.session_state.get("versao", 0)
    categoria = st.selectbox("Categoria", ["Documento do cliente", "Declaração assinada", "Contrato assinado", "Aditivo",
                                           "Comprovante de protocolo", "Comprovante de pagamento", "Ata", "Mensagem ou e-mail",
                                           "Relato complementar", "Outro"])
    sigilo = st.selectbox("Sigilo", ["Normal", "Restrito"] if pode("administrador,advogado") else ["Normal"])
    novo = st.file_uploader("Arquivo (até 10 MB)", type=["pdf", "png", "jpg", "jpeg", "docx", "txt", "eml", "mp3", "ogg"],
                            key=f"up{entidade}{rid}{versao}")
    if novo and st.button("Enviar", type="primary"):
        if novo.size > 10 * 1024 * 1024:
            st.error("Arquivo maior que 10 MB.")
            return
        caminho = f'{entidade}/{rid}/{uuid.uuid4().hex}.{novo.name.rsplit(".", 1)[-1].lower()}'
        try:
            bucket.upload(caminho, novo.getvalue(), {"content-type": novo.type or "application/octet-stream"})
        except Exception as e:
            mostrar_erro(e)
            return
        if salvar("anexos", {"entidade": entidade, "registro_id": rid, "categoria": categoria, "nome": novo.name,
                             "caminho": caminho, "sigilo": sigilo}):
            st.rerun()


def termos():
    d = carregar()
    pessoas = {p["id"]: p for p in d["pessoas"] if not p["arquivado"]}
    if not pessoas:
        st.info("Cadastre um cliente primeiro.")
        return
    pid = st.selectbox("Cliente", list(pessoas), format_func=lambda i: rotulo("pessoas", pessoas[i]))
    meus = [v for v in d["vinculos"] if v["pessoa_id"] == pid and v["lado"] == "Cliente" and not v["arquivado"]]
    fichas = {v["atendimento_id"] for v in meus if v["atendimento_id"]}
    casos = {c["id"]: c for c in d["casos"]
             if c["id"] in {v["caso_id"] for v in meus} or c["atendimento_id"] in fichas}
    cid = st.selectbox("Demanda ou processo", [None, *casos], format_func=lambda i: "—" if i is None else rotulo("casos", casos[i]))
    if cid:
        fichas_doc, casos_doc = {casos[cid]["atendimento_id"]} - {None}, {cid}
    else:
        fichas_doc, casos_doc = fichas, set(casos)
    docs = [x for x in d["documentos"] if not x["arquivado"] and (x["caso_id"] in casos_doc or x["atendimento_id"] in fichas_doc)]
    p = pessoas[pid]

    def baixar(rotulo_botao, nome, conteudo):
        st.download_button(rotulo_botao, conteudo, f"{nome}_{pid}.docx", on_click=ver, args=("pessoas", f"{pid} {nome}", False))

    baixar("Declaração de veracidade", "declaracao_veracidade", impressos.veracidade(p))
    baixar("Declaração de recebimento de documentos", "recebimento_documentos", impressos.recebimento(p, docs))
    if cid:
        baixar("Termo de ciência sobre protocolo", "ciencia_protocolo", impressos.protocolo(p, casos[cid]))
    else:
        st.caption("Escolha uma demanda para gerar o termo de protocolo.")

    st.subheader("Procuração, contrato e recibo")
    st.caption("Modelos genéricos: um advogado precisa revisar antes de usar. Para usar os do escritório, "
               "troque os arquivos em assets/modelos.")
    baixar("Procuração", "procuracao", modelos.preencher("procuracao", {**modelos.cliente(p),
                                                                        "caso": casos[cid]["titulo"] if cid else None}))
    if pode(campos.DINHEIRO) and cid:
        do_caso = [k for k in d["contratos"] if k["caso_id"] == cid]
        for k in do_caso:
            baixar(f'Contrato de honorários #{k["id"]}', f'contrato{k["id"]}',
                   modelos.preencher("contrato", modelos.contrato(p, casos[cid], k)))
        if not do_caso:
            st.caption("Cadastre o contrato desta demanda para gerar o documento.")
    if pode(campos.DINHEIRO):
        parcelas = {x["id"]: x for x in d["v_parcelas"] if x["caso_id"] in casos}
        pagos = {x["id"]: x for x in d["pagamentos"] if x["parcela_id"] in parcelas and not x["estornado"]}
        if pagos:
            pg = st.selectbox("Recibo de qual pagamento", list(pagos), format_func=lambda i:
                              f'{br(pagos[i]["data_hora"])} - {reais(pagos[i]["valor"])} - {parcelas[pagos[i]["parcela_id"]]["caso"]}')
            baixar("Recibo", f"recibo{pg}", modelos.preencher(
                "recibo", modelos.recibo(p, pagos[pg], parcelas[pagos[pg]["parcela_id"]])))


def usuarios():
    contas.botao_novo_login()
    pessoas = {p["id"]: p for p in ler("perfis")}
    st.dataframe(pd.DataFrame(pessoas.values()).reindex(columns=["nome", "perfil", "ativo", "trocar_senha", "oab_numero", "oab_uf"]).fillna("").rename(columns={"trocar_senha": "senha provisória"}), hide_index=True)
    uid = st.selectbox("Usuário", list(pessoas), format_func=lambda i: pessoas[i]["nome"])
    u = pessoas[uid]
    contas.botao_redefinir(uid, u["nome"])
    opcoes = contas.PERFIS
    with st.form(f"usuario_{uid}"):
        nome = st.text_input("Nome", u["nome"])
        perfil = st.selectbox("Perfil", opcoes, index=opcoes.index(u["perfil"]))
        ativo = st.checkbox("Acesso liberado", u["ativo"])
        oab = st.text_input("Número da OAB (para buscar intimações)", u.get("oab_numero") or "").strip()
        uf = st.text_input("UF da OAB", u.get("oab_uf") or "", max_chars=2).strip().upper()
        if st.form_submit_button("Salvar"):
            if uid == st.session_state.eu["id"] and (perfil != "administrador" or not ativo):
                st.error("Você não pode retirar o seu próprio acesso de administrador.")
            elif salvar("perfis", {"nome": nome, "perfil": perfil, "ativo": ativo, "oab_numero": oab or None, "oab_uf": uf or None}, uid):
                st.rerun()


def historico():
    nomes = {p["id"]: p["nome"] for p in ler("perfis")}
    linhas = conexao().table("historico").select("*").order("id", desc=True).range(0, 999).execute().data
    a, b, c = st.columns(3)
    tabela = a.selectbox("Cadastro", ["(todos)", *sorted({x["tabela"] for x in linhas})])
    acao = b.selectbox("Ação", ["(todas)", "Criou", "Alterou", "Visualizou", "Excluiu"])
    registro = c.text_input("Nº do registro").strip()
    linhas = [x for x in linhas if (tabela == "(todos)" or x["tabela"] == tabela) and (acao == "(todas)" or x["acao"] == acao)
              and (not registro or x["registro"] == registro)]

    def mudou(x):
        if x["acao"] != "Alterou":
            return ""
        return "; ".join(f'{k}: {x["antes"].get(k)} → {v}' for k, v in x["depois"].items() if x["antes"].get(k) != v)

    st.caption("Últimas 1.000 ações. A exportação abaixo traz tudo.")
    st.dataframe(pd.DataFrame([{"Quando": datetime.fromisoformat(x["quando"]).astimezone(FUSO).strftime("%d/%m/%Y %H:%M"),
                                "Usuário": nomes.get(x["usuario"], ""), "Ação": x["acao"], "Cadastro": x["tabela"],
                                "Nº": x["registro"], "O que mudou": mudou(x)} for x in linhas]),
                 hide_index=True, width="stretch")
    if st.button("Preparar exportação do cadastro e do histórico"):
        dados = {t: ler(t) for t in [*campos.CADASTROS, "anexos", "transferencias", "perfis", "historico", "intimacoes", "andamentos"]}
        ver("exportacao", "completa", uma_vez=False)
        st.download_button("Baixar (JSON)", json.dumps(dados, ensure_ascii=False, indent=1),
                           f"exportacao_{hoje()}.json", "application/json")
