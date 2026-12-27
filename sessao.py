"""Login que sobrevive ao F5, troca e recuperação de senha."""
import json

import streamlit as st

from base import conexao, limpar_cache

COOKIE = "bc_sessao"
DIAS = 7


def _cookie(valor, segundos):
    """Grava (ou apaga) o cookie no navegador. SameSite=Strict e, em https, Secure."""
    idade = f"; Max-Age={segundos}" if segundos is not None else ""
    st.html(f"<script>document.cookie = {json.dumps(COOKIE + '=' + valor)} + '{idade}; Path=/; SameSite=Strict'"
            " + (location.protocol === 'https:' ? '; Secure' : '');</script>", unsafe_allow_javascript=True)


def entrou(usuario_id, manter=True):
    st.session_state.uid = usuario_id
    st.session_state.manter = manter
    st.session_state.pop("saiu", None)


def restaurar():
    """Depois de um F5 a sessão do Streamlit é nova: recupera o login pelo cookie."""
    token = st.context.cookies.get(COOKIE)
    if not isinstance(token, str) or not token or st.session_state.get("saiu"):
        return
    modo, _, token = token.partition(".")
    try:
        r = conexao().auth.refresh_session(token)
        entrou(r.user.id, modo == "m")
    except Exception:
        st.session_state.saiu = True  # expirado ou revogado: apaga o cookie


def guardar():
    """O Supabase troca o token de tempos em tempos; o cookie só é regravado quando ele muda."""
    try:
        s = conexao().auth.get_session()
    except Exception:
        return
    if not s or not s.refresh_token:
        return
    manter = st.session_state.get("manter", True)
    valor = f'{"m" if manter else "s"}.{s.refresh_token}'
    if st.session_state.get("cookie") != valor:
        _cookie(valor, DIAS * 86400 if manter else None)
        st.session_state.cookie = valor


def apagar():
    if st.session_state.get("saiu"):
        _cookie("", 0)


def sair():
    try:
        conexao().auth.sign_out({"scope": "local"})  # só este computador
    finally:
        st.session_state.clear()
        st.session_state.saiu = True


def senha_ruim(nova, repetida):
    if len(nova) < 8:
        return "A senha precisa ter pelo menos 8 caracteres."
    if nova != repetida:
        return "As duas senhas não são iguais."
    return None


def _passo(email):
    st.session_state.rec_email = email
    try:
        st.rerun(scope="fragment")  # troca o conteúdo sem fechar a janela
    except st.errors.StreamlitAPIException:
        pass


def recuperar():
    """Janela em dois passos: pedir o código por e-mail e criar a nova senha."""
    email = st.session_state.get("rec_email")
    if not email:
        with st.form("pedir_codigo", border=False):
            digitado = st.text_input("Seu e-mail").strip()
            if st.form_submit_button("Gerar código", type="primary"):
                if "@" not in digitado:
                    st.error("Digite um e-mail válido.")
                    return
                try:
                    conexao().auth.reset_password_for_email(digitado)
                except Exception:
                    st.error("Não foi possível enviar agora. Aguarde alguns minutos e tente de novo.")
                    return
                _passo(digitado)
        return
    st.info(f"Se {email} estiver cadastrado, o código chegará em instantes.")
    with st.form("nova_senha", border=False):
        codigo = st.text_input("Código recebido por e-mail").strip()
        nova = st.text_input("Nova senha", type="password")
        repetida = st.text_input("Repita a nova senha", type="password")
        if st.form_submit_button("Trocar senha e entrar", type="primary"):
            if erro := senha_ruim(nova, repetida):
                st.error(erro)
                return
            try:
                # o código vale uma vez só: se a senha for recusada depois, não confere de novo
                if st.session_state.get("rec_ok") != email:
                    r = conexao().auth.verify_otp({"email": email, "token": codigo, "type": "recovery"})
                    st.session_state.rec_ok, st.session_state.rec_uid = email, r.user.id
            except Exception:
                st.error("Código inválido ou expirado. Peça um novo.")
                return
            try:
                conexao().auth.update_user({"password": nova})
            except Exception:
                st.error("O Supabase recusou essa senha. Use uma diferente e mais forte.")
                return
            entrou(st.session_state.pop("rec_uid"))
            st.session_state.pop("rec_email", None)
            st.session_state.pop("rec_ok", None)
            st.rerun()
    if st.button("Usar outro e-mail ou pedir novo código"):
        _passo(None)


def trocar_senha():
    with st.form("trocar_senha", border=False):
        atual = st.text_input("Senha atual", type="password")
        nova = st.text_input("Nova senha", type="password")
        repetida = st.text_input("Repita a nova senha", type="password")
        if st.form_submit_button("Trocar senha", type="primary"):
            if erro := senha_ruim(nova, repetida):
                st.error(erro)
                return
            try:  # confere a senha atual antes de trocar
                email = conexao().auth.get_session().user.email
                conexao().auth.sign_in_with_password({"email": email, "password": atual})
            except Exception:
                st.error("A senha atual não confere.")
                return
            try:
                conexao().auth.update_user({"password": nova})
            except Exception:
                st.error("O Supabase recusou a nova senha. Use uma diferente e mais forte.")
                return
            st.session_state.aviso = "Senha trocada."
            st.rerun()


def troca_obrigatoria():
    """Primeiro acesso ou senha redefinida pelo administrador: nada abre antes da troca."""
    st.subheader("Crie a sua senha")
    st.caption("A senha atual é provisória. Escolha uma que só você saiba.")
    with st.form("obrigatoria"):
        nova = st.text_input("Nova senha", type="password")
        repetida = st.text_input("Repita a nova senha", type="password")
        if st.form_submit_button("Salvar e entrar", type="primary"):
            if erro := senha_ruim(nova, repetida):
                st.error(erro)
                return
            try:
                conexao().auth.update_user({"password": nova})
            except Exception:
                st.error("O Supabase recusou. Use uma senha diferente da provisória e mais forte.")
                return
            limpar_cache()
            st.session_state.aviso = "Senha criada."
            st.rerun()
    st.button("Sair", on_click=sair, key="sair_troca")
