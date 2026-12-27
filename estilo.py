"""Aparência: botões do menu com ícones, cabeçalhos e cartões."""
import base64
from pathlib import Path

import streamlit as st

ICONES = Path(__file__).parent / "assets" / "icones"

BASE = """
.block-container {padding-top: 3.5rem; max-width: 1250px;}
/* não esmaece a tela enquanto atualiza */
[data-stale="true"] {opacity: 1 !important; transition: none !important;}
section[data-testid="stSidebar"] {background: #F7F8FB; border-right: 1px solid #E1E5EE;}
@media (min-width: 768px) {section[data-testid="stSidebar"] {min-width: 290px;}}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap: .3rem;}
[class*="st-key-nav_"] button {justify-content: flex-start; background: #FFF; border: 1px solid #E1E5EE;
    border-radius: 10px; padding: .15rem .6rem; min-height: 40px; color: #00285A;
    transition: background .12s, border-color .12s;}
[class*="st-key-nav_"] button:hover {background: #EEF2F9; border-color: #00285A; color: #00285A;}
[class*="st-key-nav_"] button::before {content: ""; flex: none; width: 32px; height: 32px; margin-right: .75rem;
    background: center / contain no-repeat;}
[class*="st-key-nav_"] button > div {justify-content: flex-start; flex: 1; text-align: left;}
[data-testid="stSidebarHeader"] img {height: 3rem; max-width: 100%;}
.grupo {font-size: .7rem; font-weight: 700; letter-spacing: .1em; color: #7A869A; margin: .7rem 0 .1rem .2rem;}
.titulo-menu {display: flex; align-items: center; gap: .5rem; font-weight: 700; letter-spacing: .12em; color: #00285A;}
.titulo-menu img {width: 26px; height: 26px;}
.cabecalho {display: flex; align-items: center; gap: 1rem; padding: 0 0 .9rem; margin-bottom: .6rem;
    border-bottom: 2px solid #00285A;}
.cabecalho img {width: 58px; height: 58px; padding: 6px; border: 1px solid #D5DBE7; border-radius: 50%; background: #FFF;}
.cabecalho h1 {font-family: Georgia, "Times New Roman", serif; font-size: 1.8rem; font-weight: 500; color: #00285A;
    padding: 0; margin: 0;}
[role="dialog"] [data-testid="stForm"] {border: 0; box-shadow: none; padding: 0;}
.calendario {display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 4px;}
.calendario .dia b i {display: none; font-style: normal; font-weight: 400;}
.calendario .semana {text-align: center; font-size: .75rem; font-weight: 700; color: #7A869A;}
.calendario .dia {min-height: 92px; border: 1px solid #E1E5EE; border-radius: 8px; padding: 4px; background: #FFF;}
.calendario .dia b {font-size: .8rem; color: #00285A;}
.calendario .fora {opacity: .4;}
.calendario .hoje {border: 2px solid #00285A; background: #EEF2F9;}
.calendario span {display: block; margin-top: 3px; padding: 1px 5px; border-radius: 5px; font-size: .72rem;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; background: #E3E9F4; color: #00285A;}
.calendario span.vencido {background: #FBE3E3; color: #9B1C1C;}
.calendario span.urgente {background: #FFEBD2; color: #8A4B00;}
.calendario span.feito {background: #EEE; color: #777; text-decoration: line-through;}
[class*="st-key-ev_"] button, [class*="st-key-r_"] button {justify-content: flex-start; text-align: left;}
[data-testid="stMetric"] {background: #FFF; border: 1px solid #E1E5EE; border-left: 4px solid #00285A;
    border-radius: 10px; padding: .8rem 1rem; height: 100%;}
[data-testid="stForm"] {background: #FFF; border: 1px solid #E1E5EE; border-radius: 12px;
    box-shadow: 0 2px 10px rgba(0, 40, 90, .05);}
/* celular */
@media (max-width: 640px) {
    .block-container {padding: 4.2rem .8rem 4rem;}
    .cabecalho {gap: .6rem; padding-bottom: .5rem;}
    .cabecalho img {width: 40px; height: 40px; padding: 4px;}
    .cabecalho h1 {font-size: 1.3rem;}
    .stButton button, .stDownloadButton button, .stFormSubmitButton button {min-height: 44px;}
    /* a grade do mês vira uma lista só com os dias que têm compromisso */
    .calendario {grid-template-columns: minmax(0, 1fr);}
    .calendario .semana, .calendario .fora, .calendario .vazio {display: none;}
    .calendario .dia {min-height: 0; padding: 8px;}
    .calendario .dia b i {display: inline;}
    .calendario span {white-space: normal; font-size: .85rem; padding: 4px 8px;}
    .st-key-barra_mes [data-testid="stHorizontalBlock"] {flex-direction: row; flex-wrap: wrap; gap: .5rem;}
    .st-key-barra_mes [data-testid="stColumn"] {min-width: 0; flex: 1 1 26%; width: auto;}
    .st-key-barra_mes [data-testid="stColumn"]:nth-child(n+4) {flex-basis: 100%;}
}
"""


@st.cache_data
def imagem(nome):
    return "data:image/png;base64," + base64.b64encode((ICONES / f"{nome}.png").read_bytes()).decode()


def aplicar(atual):
    regras = "".join(f".st-key-nav_{f.stem} button::before {{background-image: url({imagem(f.stem)});}}"
                     for f in ICONES.glob("*.png"))
    ativo = (f".st-key-nav_{atual} button {{background: #E3E9F4; border: 1px solid #00285A; "
             "box-shadow: inset 4px 0 0 #00285A; font-weight: 700;}")
    st.html(f"<style>{BASE}{regras}{ativo}</style>")


def cabecalho(titulo, icone):
    st.html(f'<div class="cabecalho"><img src="{imagem(icone)}" alt=""><h1>{titulo}</h1></div>')
