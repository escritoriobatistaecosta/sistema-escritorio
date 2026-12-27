"""Preenche os modelos Word de assets/modelos: troque os arquivos pelos do escritório, mantendo os {{campos}}."""
import re
from datetime import date
from io import BytesIO
from pathlib import Path

from docx import Document

from regras import reais

PASTA = Path(__file__).parent / "assets" / "modelos"
BRANCO = "________________________"
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]


def por_extenso(d):
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def preencher(nome, valores):
    doc = Document(PASTA / f"{nome}.docx")
    paragrafos = list(doc.paragraphs)
    for t in doc.tables:
        paragrafos += [p for linha in t.rows for c in linha.cells for p in c.paragraphs]
    for s in doc.sections:
        paragrafos += [*s.header.paragraphs, *s.footer.paragraphs]
    for p in paragrafos:
        if "{{" in p.text:
            novo = re.sub(r"\{\{\s*(\w+)\s*\}\}", lambda m: str(valores.get(m[1]) or BRANCO), p.text)
            for r in p.runs[1:]:
                r.text = ""
            p.runs[0].text = novo
    saida = BytesIO()
    doc.save(saida)
    return saida.getvalue()


def cliente(p):
    endereco = ", ".join(x for x in (p.get("endereco"), p.get("numero"), p.get("complemento"), p.get("bairro")) if x)
    cidade = " - ".join(x for x in (p.get("cidade"), p.get("estado")) if x)
    return {"nome": p.get("nome"), "cpf_cnpj": p.get("cpf_cnpj"), "rg": p.get("rg"),
            "nacionalidade": p.get("nacionalidade"), "estado_civil": p.get("estado_civil"),
            "profissao": p.get("profissao"), "endereco": ", ".join(x for x in (endereco, cidade, p.get("cep")) if x),
            "data": por_extenso(date.today())}


def contrato(p, caso, k):
    fixo, perc = float(k.get("valor_fixo") or 0), float(k.get("percentual") or 0)
    return {**cliente(p), "caso": caso.get("titulo"), "objeto": k.get("objeto") or caso.get("medida"),
            "modalidade": k.get("modalidade"), "valor_fixo": reais(fixo) if fixo else "não há",
            "entrada": reais(k.get("entrada")) if float(k.get("entrada") or 0) else "não há",
            "percentual": f"{perc:g}%".replace(".", ",") if perc else "não há",
            "base_calculo": k.get("base_calculo") or ("não se aplica" if not perc else None)}


def recibo(p, pagamento, parcela):
    quando = pagamento["data_hora"][:10]
    return {**cliente(p), "valor": reais(pagamento["valor"]), "forma": pagamento.get("forma"),
            "referencia": parcela.get("referencia") or f'parcela nº {parcela["id"]}', "caso": parcela.get("caso"),
            "data_pagamento": "/".join(reversed(quando.split("-"))), "recibo": pagamento["id"],
            "pagador": pagamento.get("pagador") or p.get("nome")}
