"""Backup: rode no computador do escritório (não no Streamlit).

Defina as variáveis de ambiente SUPABASE_URL e SUPABASE_SECRET_KEY antes.
A chave secreta ignora todas as regras de acesso: nunca a coloque no GitHub nem no app.
Perfis, histórico e todos os cadastros saem em JSON; os anexos, na pasta arquivos/.
Os logins (e-mail e senha) NÃO entram no backup.
"""
import json
import os
from datetime import datetime
from pathlib import Path

from supabase import create_client

TABELAS = ["perfis", "pessoas", "atendimentos", "casos", "vinculos", "documentos", "prazos", "comunicacoes",
           "contratos", "parcelas", "pagamentos", "despesas", "anexos", "transferencias", "historico", "intimacoes", "andamentos", "feriados", "listas"]

sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SECRET_KEY"])
pasta = Path("backups") / datetime.now().strftime("%Y-%m-%d_%H%M")
pasta.mkdir(parents=True)

for tabela in TABELAS:
    linhas, inicio = [], 0
    while True:
        lote = sb.table(tabela).select("*").order("id").range(inicio, inicio + 999).execute().data
        linhas += lote
        if len(lote) < 1000:
            break
        inicio += 1000
    (pasta / f"{tabela}.json").write_text(json.dumps(linhas, ensure_ascii=False, indent=1), encoding="utf-8")
    if tabela == "anexos":
        for a in linhas:
            destino = pasta / "arquivos" / a["caminho"]
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(sb.storage.from_("documentos").download(a["caminho"]))
    print(f"{tabela}: {len(linhas)}")

print("Backup salvo em", pasta)
