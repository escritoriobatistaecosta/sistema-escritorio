"""Conexão, leitura, gravação e formulários genéricos."""
from datetime import date, datetime, time
from time import monotonic
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

import campos
import preenchimento
from regras import so_documento

FUSO = ZoneInfo("America/Recife")


def conexao():
    # Um cliente POR SESSÃO. Nunca use st.cache_resource aqui: um usuário herdaria o login do outro.
    if "sb" not in st.session_state:
        from supabase import create_client
        st.session_state.sb = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
    return st.session_state.sb


def hoje():
    return datetime.now(FUSO).date()


def data_local(v):
    """Data daqui para um valor de data e hora do banco."""
    return datetime.fromisoformat(v).astimezone(FUSO).date().isoformat()


def br(d):
    return "/".join(reversed(d[:10].split("-"))) if d else ""


def meu_perfil():
    return st.session_state.eu["perfil"]


def pode(lista):
    return meu_perfil() in lista.split(",")


VALIDADE = 60  # segundos; depois disso relê, para ver o que o outro sócio alterou


def limpar_cache():
    st.session_state.pop("cache", None)


def ler(tabela):
    """Guarda a leitura na sessão do próprio usuário (nunca é compartilhada entre logins)."""
    cache = st.session_state.setdefault("cache", {})
    if tabela in cache and monotonic() - cache[tabela][0] < VALIDADE:
        return cache[tabela][1]
    linhas, inicio = [], 0
    while True:  # o Supabase devolve no máximo 1000 linhas por consulta
        lote = conexao().table(tabela).select("*").order("id").range(inicio, inicio + 999).execute().data
        linhas += lote
        if len(lote) < 1000:
            break
        inicio += 1000
    cache[tabela] = (monotonic(), linhas)
    return linhas


def ver(tabela, registro, uma_vez=True):
    """Registra quem visualizou."""
    chave = f"{tabela}:{registro}"
    vistos = st.session_state.setdefault("vistos", set())
    if not uma_vez or chave not in vistos:
        conexao().rpc("registrar_acesso", {"p_tabela": tabela, "p_registro": str(registro)}).execute()
        vistos.add(chave)


def rotulo(tabela, r):
    if tabela == "perfis":
        return r["nome"]
    if tabela == "pessoas":
        return f'{r["nome"]} ({r.get("cpf_cnpj") or "sem documento"}) #{r["id"]}'
    if tabela == "casos":
        return f'#{r["id"]} {r["titulo"]}'
    if tabela == "atendimentos":
        return f'Ficha #{r["id"]} {br(r["data_hora"])} {", ".join(r.get("areas") or [])}'
    if tabela == "contratos":
        return f'Contrato #{r["id"]} (caso #{r["caso_id"]}) {r["modalidade"]}'
    if tabela == "v_parcelas":
        return f'#{r["id"]} {r["caso"]} - venc. {br(r["vencimento"])} - saldo R$ {float(r["saldo"]):.2f}'
    texto = r.get("descricao") or r.get("assunto") or r.get("referencia") or r.get("pagador") or r.get("papel") or ""
    return f'#{r["id"]} {texto}'


def campo(c, valor, chave):
    nome, titulo, tipo = c[:3]
    preenchido = chave in st.session_state
    if tipo == "texto":
        return st.text_input(titulo, "" if preenchido else valor or "", key=chave).strip() or None
    if tipo == "longo":
        return st.text_area(titulo, valor or "", key=chave).strip() or None
    if tipo == "sim":
        padrao = valor if valor is not None else nome in ("obrigatorio", "usa_em_despesas", "exige_contas")
        return st.checkbox(titulo, padrao, key=chave)
    if tipo in ("numero", "inteiro"):
        conv = int if tipo == "inteiro" else float
        return st.number_input(titulo, min_value=conv(0), value=None if valor is None else conv(valor),
                               step=conv(1), key=chave)
    if tipo == "data":
        v = st.date_input(titulo, date.fromisoformat(valor[:10]) if valor else None, format="DD/MM/YYYY",
                          min_value=date(1900, 1, 1), max_value=date(2100, 12, 31), key=chave)
        return v.isoformat() if v else None
    if tipo == "hora":
        v = st.time_input(titulo, time.fromisoformat(valor) if valor else None, key=chave)
        return v.isoformat() if v else None
    if tipo == "datahora":
        atual = datetime.fromisoformat(valor).astimezone(FUSO) if valor else None
        if atual is None and nome == "data_hora":
            atual = datetime.now(FUSO)
        a, b = st.columns(2)
        d = a.date_input(titulo, atual.date() if atual else None, format="DD/MM/YYYY", key=chave)
        h = b.time_input("Hora", atual.time().replace(second=0, microsecond=0) if atual else time(18, 0), key=chave + "h")
        if not d:
            return None
        novo = datetime.combine(d, h, FUSO)
        # sem mudança de data/hora, mantém o valor original (com os segundos)
        if valor and novo == datetime.fromisoformat(valor).astimezone(FUSO).replace(second=0, microsecond=0):
            return valor
        return novo.isoformat()
    if tipo == "lista":
        opcoes = c[3]
        return st.selectbox(titulo, opcoes, index=opcoes.index(valor) if valor in opcoes else 0, key=chave) or None
    if tipo == "multi":
        return st.multiselect(titulo, c[3], [v for v in (valor or []) if v in c[3]], key=chave)
    if tipo == "ref":
        mapa = {r["id"]: rotulo(c[3], r) for r in ler(c[3])}
        ids = [None, *mapa]
        return st.selectbox(titulo, ids, index=ids.index(valor) if valor in ids and not preenchido else 0,
                            format_func=lambda i: mapa.get(i, "—"), key=chave)


def salvar(tabela, dados, id_=None):
    try:
        if id_ is None:
            # campos vazios ficam de fora, para o banco aplicar o padrão
            criado = conexao().table(tabela).insert({k: v for k, v in dados.items() if v is not None}).execute().data
        else:
            # o RLS não dá erro ao bloquear uma alteração: ela apenas não atinge nenhuma linha
            if not conexao().table(tabela).update(dados).eq("id", id_).execute().data:
                st.error("Seu perfil não tem permissão para alterar este registro.")
                return False
    except Exception as e:
        mostrar_erro(e)
        return False
    limpar_cache()
    if tabela in ("prazos", "casos"):
        st.session_state.sincronizar_agenda = True
    st.session_state.aviso = "Salvo."
    st.session_state.versao = st.session_state.get("versao", 0) + 1  # limpa o formulário
    return criado[0]["id"] if id_ is None else id_


def mostrar_erro(e):
    texto = getattr(e, "message", None) or str(e)
    if "TRAVA:" in texto:
        st.error(texto.split("TRAVA:")[1].split("\n")[0].strip(" '}").capitalize())
    elif "pessoas_documento" in texto:
        st.error("Já existe um cadastro com esse CPF/CNPJ.")
    elif "protocolo_completo" in texto:
        st.error("Preencha o número do processo e a data do protocolo juntos.")
    elif "data_obrigatoria" in texto:
        st.error("Informe a data final ou do compromisso.")
    elif "row-level security" in texto:
        st.error("Seu perfil não tem permissão para isso.")
    else:
        st.error(f"Não foi possível salvar. Confira os campos obrigatórios (*). Detalhe: {texto}")


def imprimir(titulo, secoes, chave):
    """Botão que gera o PDF só quando clicado."""
    from impressao import pdf
    st.download_button("🖨️ Imprimir (PDF)", lambda: pdf(titulo, secoes), f"{chave}.pdf", "application/pdf",
                       key=f"imp_{chave}", on_click="ignore")


def quadro(linhas, colunas, definicao, vazio="Nada para mostrar.", chave=None, ao_clicar=None):
    """Mostra registros com os nomes no lugar dos códigos e datas em formato brasileiro."""
    if not linhas:
        st.caption(vazio)
        return
    df = pd.DataFrame(linhas)
    colunas = [c for c in ["id", *colunas] if c in df]
    df = df[colunas].copy()
    for c in definicao:
        nome, tipo = c[0], c[2]
        if nome not in df:
            continue
        if tipo == "ref":
            mapa = {r["id"]: rotulo(c[3], r) for r in ler(c[3])}
            df[nome] = df[nome].map(mapa)
        elif tipo in ("data", "datahora"):
            df[nome] = df[nome].map(lambda v: br(v) if isinstance(v, str) else "")
        elif tipo == "multi":
            df[nome] = df[nome].map(lambda v: ", ".join(v or []))
    for nome in df.columns:  # campo vazio aparece em branco, não como "None"
        if not pd.api.types.is_numeric_dtype(df[nome]):
            df[nome] = df[nome].astype(object).fillna("")
    nomes = {c[0]: c[1].replace(" *", "") for c in definicao if c[0]}
    extra = {"key": chave, "on_select": ao_clicar, "selection_mode": "single-row"} if ao_clicar else {}
    tabela = df.rename(columns={**nomes, "id": "Nº"})
    st.dataframe(tabela, hide_index=True, width="stretch", **extra)
    return tabela


def marcar(tabela, chave, ids):
    """Clique numa linha da lista: pede para abrir a janela desse registro."""
    marcadas = st.session_state[chave].selection.rows
    if marcadas:
        if tabela in ("pessoas", "casos") and pode(campos.TODOS) and st.session_state.get("pagina") != "ficha":
            from ficha import abrir_ficha
            abrir_ficha(tabela, ids[marcadas[0]])
        else:
            st.session_state.abrir = (tabela, ids[marcadas[0]])
        st.session_state[f"n_{tabela}"] = st.session_state.get(f"n_{tabela}", 0) + 1  # desmarca a linha


def mudancas(dados, atual):
    """Só o que o usuário mexeu: assim não se desfaz o que o outro sócio alterou em outros campos."""
    def normal(v):
        return None if v in ("", []) else v
    return {k: v for k, v in dados.items() if normal(v) != normal(atual.get(k))}


def formulario(definicao, atual, prefixo):
    """Cada seção vira uma aba; campos curtos em duas colunas."""
    grupos = [["Principal", []]]
    for c in definicao:
        if c[2] == "secao":
            grupos.append([c[1], []])
        else:
            grupos[-1][1].append(c)
    grupos = [g for g in grupos if g[1]]
    areas = st.tabs([t.split(" (")[0] for t, _ in grupos]) if len(grupos) > 1 else [st.container()]
    dados = {}
    for area, (titulo, itens) in zip(areas, grupos):
        with area:
            if "(" in titulo:
                st.caption(titulo[titulo.index("(") + 1:].rstrip(")"))
            colunas, i = None, 0
            for c in itens:
                chave = f"{prefixo}_{c[0]}"
                if c[2] in ("longo", "multi", "datahora"):
                    dados[c[0]] = campo(c, atual.get(c[0]), chave)
                    colunas, i = None, 0
                else:
                    if i % 2 == 0:
                        colunas = st.columns(2, vertical_alignment="bottom")
                    with colunas[i % 2]:
                        dados[c[0]] = campo(c, atual.get(c[0]), chave)
                    i += 1
    return dados


# campo de ligação -> (cadastro, o que pedir para criar na hora)
CRIAVEIS = {
    "pessoa_id": ("pessoas", "cliente", [("nome", "Nome *"), ("cpf_cnpj", "CPF ou CNPJ"), ("telefone", "Telefone")]),
    "cliente": ("pessoas", "cliente", [("nome", "Nome *"), ("cpf_cnpj", "CPF ou CNPJ"), ("telefone", "Telefone")]),
    "caso_id": ("casos", "demanda ou processo", [("titulo", "Título *")]),
}


def criar_na_hora(campo_destino, prefixo):
    """Cadastra o cliente ou o caso sem fechar o formulário e já deixa selecionado."""
    tabela, nome, itens = CRIAVEIS[campo_destino]
    versao = st.session_state.get(f"v_{prefixo}", 0)
    with st.expander(f"➕ Não está na lista? Cadastrar {nome} agora"):
        with st.form(f"criar_{prefixo}_{campo_destino}_{versao}", border=False):
            dados = {c: st.text_input(t, key=f"q_{prefixo}_{campo_destino}_{c}_{versao}").strip() or None for c, t in itens}
            if st.form_submit_button(f"Cadastrar {nome}"):
                dados, erro = preenchimento.arrumar(dados)
                if erro or not dados[itens[0][0]]:
                    st.error(erro or "Preencha o campo obrigatório (*).")
                    return
                try:
                    criado = conexao().table(tabela).insert({k: v for k, v in dados.items() if v}).execute().data[0]
                except Exception as e:
                    mostrar_erro(e)
                    return
                limpar_cache()
                st.session_state[f"{prefixo}_{campo_destino}"] = criado["id"]
                st.session_state[f"v_{prefixo}"] = versao + 1
                st.toast(f"{nome.capitalize()} cadastrado e selecionado.", icon="✅")
                recarregar_janela()


def recarregar_janela():
    try:
        st.rerun(scope="fragment")  # mantém a janela aberta
    except st.errors.StreamlitAPIException:
        pass


def preencher_cep(prefixo, atual):
    with st.expander("📍 Preencher o endereço pelo CEP"):
        with st.form(f"cep_{prefixo}", border=False):
            cep = st.text_input("CEP", atual or "", key=f"busca_cep_{prefixo}")
            if st.form_submit_button("Buscar endereço"):
                achado = preenchimento.buscar_cep(cep)
                if not achado:
                    st.error("CEP não encontrado. Preencha o endereço à mão.")
                    return
                for nome, valor in achado.items():
                    st.session_state[f"{prefixo}_{nome}"] = valor
                st.success("Endereço preenchido na aba “Endereço e contatos”. Confira e clique em Salvar.")


def editor(tabela, id_, padroes=None):
    """Conteúdo da janela de inclusão/edição."""
    _, definicao, _, _ = campos.CADASTROS[tabela]
    por_id = {r["id"]: r for r in ler(tabela)}
    if id_ is not None:
        ver(tabela, id_)
        st.caption(rotulo(tabela, por_id[id_]))
    atual = por_id.get(id_, padroes or {})
    versao = st.session_state.get("versao", 0)
    prefixo = f"{tabela}_{id_}_{versao}"
    nomes = [c[0] for c in definicao]
    novo_caso = tabela == "casos" and id_ is None  # o cliente do caso fica em Participantes
    for destino in (["cliente"] if novo_caso else []) + [n for n in ("pessoa_id", "caso_id") if n in nomes]:
        criar_na_hora(destino, prefixo)
    if "cep" in nomes:
        preencher_cep(prefixo, atual.get("cep"))
    with st.form(f"form_{prefixo}", border=False):
        cliente = campo(("cliente", "Cliente", "ref", "pessoas"), atual.get("cliente"), f"{prefixo}_cliente") \
            if novo_caso else None
        usar_lista = st.checkbox("Criar os documentos e tarefas da lista desta área", True, key=f"{prefixo}_lista") \
            if novo_caso else False
        dados = formulario(definicao, atual, prefixo)
        confirma = st.checkbox("Confirmo o arquivamento", key=f"conf_{prefixo}") if "arquivado" in dados else False
        if st.form_submit_button("Salvar", type="primary"):
            if id_ is not None:
                dados = mudancas(dados, atual)
            dados, erro = preenchimento.arrumar(dados)
            if erro:
                st.error(erro)
            elif not dados:
                st.info("Nada foi alterado.")
            elif dados.get("arquivado") and not atual.get("arquivado") and not confirma:
                st.error("Marque “Confirmo o arquivamento” para arquivar.")
            elif salvo := salvar(tabela, dados, id_):
                if novo_caso and usar_lista:
                    from telas3 import aplicar_lista
                    aplicar_lista(salvo, dados.get("area"), dados.get("responsavel_id") or st.session_state.eu["id"])
                if cliente and not salvar("vinculos", {"pessoa_id": cliente, "caso_id": salvo, "lado": "Cliente",
                                                       "papel": "Cliente principal"}):
                    st.session_state.aviso = "Demanda salva, mas o cliente não foi ligado: use Participantes."
                st.rerun()  # fecha a janela e atualiza a lista


def janela(titulo, funcao, *args):
    st.dialog(titulo, width="large", on_dismiss="rerun")(funcao)(*args)


def cadastro(tabela):
    titulo, definicao, colunas, _ = campos.CADASTROS[tabela]
    linhas = ler(tabela)
    ver(tabela, "lista")
    a, b, c = st.columns([5, 1.4, 1.2], vertical_alignment="bottom")
    busca = a.text_input("Buscar (nome, CPF/CNPJ, número do processo...)", key=f"busca_{tabela}").lower()
    arquivados = b.checkbox("Arquivados", key=f"arq_{tabela}", help="Mostrar também os arquivados")
    quem_grava = {"feriados": campos.ADVOGADOS, "listas": campos.ADVOGADOS, campos.DINHEIRO: campos.DINHEIRO}.get(
        tabela, campos.DINHEIRO if campos.CADASTROS[tabela][3] == campos.DINHEIRO else campos.OPERACAO)
    novo = pode(quem_grava) and c.button("➕ Novo", key=f"novo_{tabela}", type="primary", width="stretch")
    doc = so_documento(busca)
    filtradas = [r for r in linhas if (arquivados or not r.get("arquivado")) and (
        not busca or any(busca in str(v).lower() for v in r.values())
        or (len(doc) >= 11 and doc == so_documento(r.get("cpf_cnpj"))))]
    if filtradas:
        st.caption(f"{len(filtradas)} registro(s). Marque uma linha para abrir.")
    chave = f'lista_{tabela}_{st.session_state.get(f"n_{tabela}", 0)}'
    tabela_tela = quadro(filtradas, colunas, definicao, "Nada cadastrado ainda.", chave,
                         lambda: marcar(tabela, chave, [r["id"] for r in filtradas]))
    if tabela_tela is not None:
        imprimir(titulo, [("", tabela_tela)], tabela)
    pedido = st.session_state.pop("abrir", None)
    if novo:
        janela(f"Novo · {titulo}", editor, tabela, None)
    elif pedido and pedido[0] == tabela:
        janela(f"Editar · {titulo}", editor, tabela, pedido[1])
