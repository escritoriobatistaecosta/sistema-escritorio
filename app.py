"""Batista & Costa Advocacia: controle do escritório (Streamlit + Supabase)."""
from functools import partial
from pathlib import Path

import streamlit as st

import calendario
import campos
import estilo
import ficha
import sessao
import telas
import telas3
from base import cadastro, conexao, janela, ler, limpar_cache, pode

ASSETS = Path(__file__).parent / "assets"
st.set_page_config(page_title="Batista & Costa Advocacia", page_icon=str(ASSETS / "icone.png"), layout="wide")


def login():
    _, meio, _ = st.columns([1, 2, 1])
    with meio:
        st.image(str(ASSETS / "logo.png"), width="stretch")
        with st.form("login"):
            email = st.text_input("E-mail")
            senha = st.text_input("Senha", type="password")
            manter = st.checkbox(f"Manter conectado por {sessao.DIAS} dias (só no seu computador)", True)
            if st.form_submit_button("Entrar", type="primary"):
                try:
                    r = conexao().auth.sign_in_with_password({"email": email, "password": senha})
                except Exception:
                    st.error("E-mail ou senha incorretos.")
                else:
                    sessao.entrou(r.user.id, manter)
                    st.rerun()
        if st.button("Esqueci minha senha", type="tertiary"):
            janela("Recuperar senha", sessao.recuperar)


# (grupo, ícone, nome, função, perfis)
def paginas():
    """Menu na ordem do fluxo recomendado, só com o que o perfil pode usar."""
    def tela(grupo, icone, nome, tabela):
        return (grupo, icone, nome, partial(cadastro, tabela), campos.CADASTROS[tabela][3])

    menu = [
        ("VISÃO GERAL", "painel", "Painel", telas.painel, campos.TODOS),
        ("VISÃO GERAL", "calendario", "Calendário de prazos", calendario.calendario, campos.LEITORES),
        ("VISÃO GERAL", "calculadora", "Calculadora de prazos", telas3.calculadora, campos.TODOS),
        ("VISÃO GERAL", "abas", "Abas de processos", telas.abas, campos.TODOS),
        ("ATENDIMENTO", "rapido", "Cadastro rápido", telas.cadastro_rapido, campos.OPERACAO),
        tela("ATENDIMENTO", "pessoas", "Pessoas", "pessoas"),
        tela("ATENDIMENTO", "atendimentos", "Atendimentos", "atendimentos"),
        ("PROCESSOS", "intimacoes", "Intimações", telas3.intimacoes, campos.OPERACAO),
        tela("PROCESSOS", "casos", "Demandas e processos", "casos"),
        tela("PROCESSOS", "vinculos", "Participantes", "vinculos"),
        tela("PROCESSOS", "documentos", "Documentos", "documentos"),
        tela("PROCESSOS", "prazos", "Prazos e agenda", "prazos"),
        tela("PROCESSOS", "comunicacoes", "Comunicações", "comunicacoes"),
        ("PROCESSOS", "anexos", "Anexos", telas.anexos, campos.TODOS),
        ("PROCESSOS", "termos", "Documentos para assinar", telas.termos, campos.OPERACAO),
        tela("FINANCEIRO", "contratos", "Contratos", "contratos"),
        ("FINANCEIRO", "gerar", "Gerar parcelas", telas.parcelamento, campos.DINHEIRO),
        tela("FINANCEIRO", "parcelas", "Parcelas", "parcelas"),
        tela("FINANCEIRO", "pagamentos", "Pagamentos", "pagamentos"),
        tela("FINANCEIRO", "despesas", "Despesas", "despesas"),
        ("FINANCEIRO", "fechamento", "Fechamento financeiro", telas.fechamento_financeiro, campos.DINHEIRO),
        ("FINANCEIRO", "relatorio", "Relatório financeiro", telas3.relatorio, campos.DINHEIRO),
        tela("ADMINISTRAÇÃO", "feriados", "Feriados", "feriados"),
        tela("ADMINISTRAÇÃO", "listas", "Listas por ação", "listas"),
        ("ADMINISTRAÇÃO", "usuarios", "Usuários", telas.usuarios, "administrador"),
        ("ADMINISTRAÇÃO", "historico", "Histórico e exportação", telas.historico, "administrador"),
    ]
    return [m for m in menu if pode(m[4])]


def ir(pagina):
    st.session_state.pagina = pagina
    st.session_state.navegou = st.session_state.get("navegou", 0) + 1


def pesquisar():
    if st.session_state.busca_geral.strip():
        st.session_state.termo = st.session_state.busca_geral
        st.session_state.pagina = "busca"
        st.session_state.busca_geral = ""
        st.session_state.navegou = st.session_state.get("navegou", 0) + 1


def fechar_menu_no_celular():
    """No celular o menu cobre a tela: fecha depois de escolher a página."""
    vez = st.session_state.get("navegou", 0)
    if vez != st.session_state.get("menu_fechado", 0):
        st.session_state.menu_fechado = vez
        st.html(f"<script>/* {vez} */ if (window.innerWidth <= 640) "
                "document.querySelector('[data-testid=\"stSidebarCollapseButton\"] button')?.click();</script>",
                unsafe_allow_javascript=True)


def main():
    if "uid" not in st.session_state:
        sessao.restaurar()
    if "uid" not in st.session_state:
        estilo.aplicar("nenhum")
        sessao.apagar()
        login()
        return
    # o bloqueio no banco (RLS) é imediato; a tela se atualiza em até 60 segundos
    eu = next((p for p in ler("perfis") if p["id"] == st.session_state.uid), None)
    if not eu or not eu["ativo"]:
        st.warning("Seu acesso ainda não foi liberado pelo administrador.")
        st.button("Verificar de novo", on_click=limpar_cache)
        st.button("Sair", on_click=sessao.sair)
        return
    st.session_state.eu = eu
    if eu.get("trocar_senha"):
        estilo.aplicar("nenhum")
        _, meio, _ = st.columns([1, 2, 1])
        with meio:
            st.image(str(ASSETS / "logo.png"), width="stretch")
            sessao.troca_obrigatoria()
        sessao.guardar()
        return
    menu = paginas()
    icones = [m[1] for m in menu]
    atual = st.session_state.get("pagina")
    if atual not in icones and atual not in ("ficha", "busca"):
        atual = icones[0]
    estilo.aplicar(atual)
    st.logo(str(ASSETS / "logo_horizontal.png"), size="large", icon_image=str(ASSETS / "icone.png"))
    with st.sidebar:
        st.text_input("Buscar em tudo", key="busca_geral", on_change=pesquisar, placeholder="🔎 Buscar em tudo (Enter)",
                      label_visibility="collapsed")
        st.html(f'<div class="titulo-menu"><img src="{estilo.imagem("menu")}" alt="">MENU</div>')
        grupo = None
        for g, icone, nome, _, _ in menu:
            if g != grupo:
                st.html(f'<div class="grupo">{g}</div>')
                grupo = g
            st.button(nome, key=f"nav_{icone}", on_click=ir, args=(icone,), width="stretch")
        st.divider()
        st.caption(f'{eu["nome"]} · {eu["perfil"]}')
        a, b = st.columns(2)
        a.button("Atualizar", on_click=limpar_cache, width="stretch", help="Busca no banco o que mudou")
        b.button("Sair", on_click=sessao.sair, width="stretch")
        senha = st.button("Trocar senha", key="senha", width="stretch")
    if atual == "ficha":
        tabela = (st.session_state.get("ficha") or ("pessoas",))[0]
        icone, nome, funcao = tabela, "Ficha do cliente" if tabela == "pessoas" else "Ficha do processo", ficha.ficha
    elif atual == "busca":
        icone, nome, funcao = "abas", "Busca geral", ficha.busca
    else:
        _, icone, nome, funcao, _ = menu[icones.index(atual)]
    estilo.cabecalho(nome, icone)
    if aviso := st.session_state.pop("aviso", None):
        st.toast(aviso, icon="✅")
    if senha:
        janela("Trocar senha", sessao.trocar_senha)
    else:
        funcao()
    fechar_menu_no_celular()
    if st.session_state.pop("sincronizar_agenda", False):
        calendario.sincronizar_em_segundo_plano()
    sessao.guardar()


main()
