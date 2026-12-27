"""Regras de negócio sem tela."""
import calendar
import re
from datetime import date, timedelta
from decimal import ROUND_DOWN, Decimal


def so_documento(texto):
    return re.sub(r"[^0-9A-Z]", "", (texto or "").upper())


def reais(v):
    return f"R$ {float(v or 0):,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")


def somar_meses(d, meses, dia=None):
    m = d.month - 1 + meses
    ano, mes = d.year + m // 12, m % 12 + 1
    return date(ano, mes, min(dia or d.day, calendar.monthrange(ano, mes)[1]))


def gerar_parcelas(total, quantidade, primeiro, periodicidade="Mensal"):
    """Divide o total; a última parcela absorve a diferença de centavos."""
    total = Decimal(str(total or 0)).quantize(Decimal("0.01"))
    if quantidade < 1 or total <= 0:
        return []
    base = (total / quantidade).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    if base <= 0:
        return []
    valores = [base] * (quantidade - 1) + [total - base * (quantidade - 1)]
    passo = {"Semanal": 7, "Quinzenal": 15}.get(periodicidade)
    return [{"numero": i + 1, "tipo": "Parcela", "referencia": f"Parcela {i + 1}/{quantidade}",
             "vencimento": (primeiro + timedelta(days=passo * i) if passo else somar_meses(primeiro, i)).isoformat(),
             "valor": float(v)} for i, v in enumerate(valores)]


def classificar(caso, documentos, parcelas, contratos):
    """A aba é calculada pelos dados; o caso nunca é copiado."""
    faltam = [d for d in documentos if not d["arquivado"] and d["situacao"] == "Faltante" and d["obrigatorio"]
              and (d["caso_id"] == caso["id"]
                   or (caso.get("atendimento_id") and d["atendimento_id"] == caso["atendimento_id"]))]
    minhas = [p for p in parcelas if p["caso_id"] == caso["id"] and p["saldo"] > 0]
    meus = [c for c in contratos if c["caso_id"] == caso["id"]]
    motivos = []
    if any(c["situacao"] in ("Não assinado", "Enviado ao cliente") for c in meus):
        motivos.append("Contrato não assinado")
    if any(p["status"] == "Vencida" and p["tipo"] == "Entrada" for p in minhas):
        motivos.append("Entrada não paga")
    if any(p["status"] == "Vencida" and p["tipo"] != "Entrada" for p in minhas):
        motivos.append("Parcela vencida")
    if minhas and not motivos:
        motivos.append("Aguardando pagamento")
    if "Aguardando pagamento de custas" in (caso.get("preparacao") or []):
        motivos.append("Custas não pagas")
    return {
        "protocolado": bool(caso.get("numero_processo")),
        "faltantes": [d["descricao"] for d in faltam],
        "motivos": motivos,
        "em_aberto": round(sum(float(p["saldo"]) for p in minhas), 2),
        "vencimento": min((p["vencimento"] for p in minhas), default=None),
    }


def fechamento(contrato, parcelas, despesas):
    """Quadros 7.1.2 e 7.7.2 do manual, para um contrato."""
    ps = [p for p in parcelas if p["contrato_id"] == contrato["id"] and p["status"] not in ("Cancelada", "Renegociada", "Devolvida")]
    ds = [d for d in despesas if d["caso_id"] == contrato["caso_id"] and not d["cancelada"]]

    def soma(itens, campo="valor"):
        return sum(float(i[campo] or 0) for i in itens)

    percentual = float(contrato["percentual"] or 0) / 100
    estimado = percentual * float(contrato["valor_base_recebido"] or contrato["valor_base_estimado"] or 0)
    adiantado = soma([d for d in ds if d["natureza"] == "Adiantamento do cliente"])
    gasto = soma([d for d in ds if d["natureza"] == "Despesa"])
    contratado = float(contrato["valor_fixo"] or 0) + estimado
    recebido = soma(ps, "pago")
    return {
        "Total contratado (fixo + percentual estimado)": contratado,
        "Valor estimado do percentual": estimado,
        "Entradas previstas": soma([p for p in ps if p["tipo"] == "Entrada"]),
        "Parcelas previstas": soma([p for p in ps if p["tipo"] != "Entrada" and p["tipo"] != "Percentual de êxito"]),
        "Percentuais lançados": soma([p for p in ps if p["tipo"] == "Percentual de êxito"]),
        "Recebido em honorários": recebido,
        "Pagamentos parciais": soma([p for p in ps if 0 < float(p["pago"]) and float(p["saldo"]) > 0], "pago"),
        "Vencido": soma([p for p in ps if p["status"] == "Vencida"], "saldo"),
        "A vencer": soma([p for p in ps if p["status"] != "Vencida"], "saldo"),
        "Saldo em aberto (parcelas lançadas)": soma(ps, "saldo"),
        "Ainda a receber sobre o contratado": max(contratado - recebido, 0),
        "Adiantamentos recebidos": adiantado,
        "Despesas e custas": gasto,
        "Saldo de adiantamento a prestar contas": adiantado - gasto if adiantado else 0,
    }


def formatar_documento(texto):
    """CPF ou CNPJ (inclusive o alfanumérico) com pontuação; o resto fica como foi digitado."""
    d = so_documento(texto)
    if len(d) == 11 and d.isdigit():
        return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"
    if len(d) == 14 and d[12:].isdigit():
        return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
    return texto


def documento_valido(texto):
    """Confere os dígitos verificadores. Só julga o que tem jeito de CPF (11) ou CNPJ (14)."""
    d = so_documento(texto)

    def digito(base, pesos):
        resto = sum((ord(c) - 48) * p for c, p in zip(base, pesos)) % 11
        return "0" if resto < 2 else str(11 - resto)

    if len(d) == 11 and d.isdigit():
        if len(set(d)) == 1:
            return False
        a = digito(d[:9], range(10, 1, -1))
        return d[9:] == a + digito(d[:9] + a, range(11, 1, -1))
    if len(d) == 14 and d[12:].isdigit():
        if len(set(d)) == 1:
            return False
        pesos = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        a = digito(d[:12], pesos[1:])
        return d[12:] == a + digito(d[:12] + a, pesos)
    return True


def formatar_telefone(texto):
    d = re.sub(r"\D", "", texto or "")
    if (texto or "").strip().startswith("+") or len(d) not in (10, 11):
        return texto
    return f"({d[:2]}) {d[2:-4]}-{d[-4:]}"


def formatar_cep(texto):
    d = re.sub(r"\D", "", texto or "")
    return f"{d[:5]}-{d[5:]}" if len(d) == 8 else texto
