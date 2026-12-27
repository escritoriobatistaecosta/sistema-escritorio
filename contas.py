"""Criar logins e redefinir senhas pelo sistema (só administrador).

Usa a chave secret do Supabase, que fica apenas no servidor (secrets.toml) e nunca vai para o navegador.
"""
import streamlit as st

from base import conexao, limpar_cache, mostrar_erro
from sessao import senha_ruim

PERFIS = ["administrador", "advogado", "financeiro", "atendimento", "estagiario", "correspondente", "consulta"]


def chave_secreta():
    try:
        return st.secrets.get("SUPABASE_SECRET_KEY")
    except Exception:
        return None


def cliente_admin():
    """Cliente separado e descartável: o cliente do usuário logado nunca recebe a chave secret."""
    from supabase import create_client
    return create_client(st.secrets["SUPABASE_URL"], chave_secreta())


def sou_administrador():
    """Confere direto no banco (sem cache) antes de usar a chave secret."""
    r = conexao().table("perfis").select("*").eq("id", st.session_state.uid).execute().data
    return bool(r) and r[0]["perfil"] == "administrador" and r[0]["ativo"]


def novo_login():
    with st.form("novo_login", border=False):
        nome = st.text_input("Nome *").strip()
        email = st.text_input("E-mail *").strip().lower()
        perfil = st.selectbox("Perfil", PERFIS, index=1)
        senha = st.text_input("Senha provisória *", type="password", help="Pelo menos 8 caracteres")
        repetida = st.text_input("Repita a senha *", type="password")
        oab = st.text_input("Número da OAB (se for advogado)").strip()
        uf = st.text_input("UF da OAB", max_chars=2).strip().upper()
        if not st.form_submit_button("Criar login", type="primary"):
            return
    if not nome or "@" not in email:
        st.error("Preencha o nome e um e-mail válido.")
        return
    if erro := senha_ruim(senha, repetida):
        st.error(erro)
        return
    if not sou_administrador():
        st.error("Só um administrador pode criar logins.")
        return
    try:
        criado = cliente_admin().auth.admin.create_user(
            {"email": email, "password": senha, "email_confirm": True}).user
    except Exception as e:
        texto = str(e).lower()
        st.error("Já existe um login com esse e-mail." if "already" in texto else
                 f"O Supabase não criou o login. Confira a chave SUPABASE_SECRET_KEY e a senha. ({type(e).__name__})")
        return
    try:
        ok = conexao().table("perfis").update(
            {"nome": nome, "perfil": perfil, "ativo": True, "trocar_senha": True,
             "oab_numero": oab or None, "oab_uf": uf or None}
        ).eq("id", criado.id).execute().data
    except Exception as e:
        mostrar_erro(e)
        ok = None
    limpar_cache()
    if not ok:
        st.error("O login foi criado, mas está sem acesso. Feche a janela e libere o acesso na lista de usuários.")
        return
    st.session_state.aviso = f"Login de {nome} criado. A senha será trocada no primeiro acesso."
    st.rerun()


def botao_novo_login():
    if not chave_secreta():
        st.info("Para criar logins por aqui, coloque SUPABASE_SECRET_KEY no secrets.toml (veja o LEIAME).")
        return
    if st.button("➕ Novo login", type="primary", key="novo_login_btn"):
        from base import janela
        janela("Novo login", novo_login)


def redefinir_senha(uid, nome):
    st.write(f"Nova senha provisória para **{nome}**. No próximo acesso o sistema pede a troca.")
    with st.form(f"redefinir_{uid}", border=False):
        senha = st.text_input("Senha provisória *", type="password", help="Pelo menos 8 caracteres")
        repetida = st.text_input("Repita a senha *", type="password")
        if not st.form_submit_button("Redefinir senha", type="primary"):
            return
    if erro := senha_ruim(senha, repetida):
        st.error(erro)
        return
    if not sou_administrador() or uid == st.session_state.uid:
        st.error("Só um administrador pode redefinir a senha de outra pessoa.")
        return
    try:  # marca antes: confere que o versao4.sql foi rodado e já bloqueia o acesso antigo
        if not conexao().rpc("exigir_troca_senha", {"p_id": uid}).execute().data:
            st.error("Usuário não encontrado.")
            return
    except Exception as e:
        mostrar_erro(e)
        return
    try:
        cliente_admin().auth.admin.update_user_by_id(uid, {"password": senha})
        # a troca da senha limpa a marca no banco, por isso marca de novo
        conexao().rpc("exigir_troca_senha", {"p_id": uid}).execute()
    except Exception as e:
        st.error("A senha não foi trocada e o acesso ficou bloqueado até redefinir. "
                 f"Confira a chave SUPABASE_SECRET_KEY e tente de novo. ({type(e).__name__})")
        return
    limpar_cache()
    st.session_state.aviso = f"Senha de {nome} redefinida."
    st.rerun()


def botao_redefinir(uid, nome):
    if chave_secreta() and uid != st.session_state.uid:
        if st.button("🔑 Redefinir senha", key="redefinir_btn"):
            from base import janela
            janela("Redefinir senha", redefinir_senha, uid, nome)
