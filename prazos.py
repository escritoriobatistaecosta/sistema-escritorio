"""Calculadora de prazos. É uma sugestão: o advogado confere antes de salvar."""
from datetime import date, timedelta

NACIONAIS = {(1, 1): "Confraternização Universal", (4, 21): "Tiradentes", (5, 1): "Dia do Trabalho",
             (9, 7): "Independência", (10, 12): "Nossa Senhora Aparecida", (11, 2): "Finados",
             (11, 15): "Proclamação da República", (11, 20): "Consciência Negra", (12, 25): "Natal"}


def no_recesso(d):
    return (d.month == 12 and d.day >= 20) or (d.month == 1 and d.day <= 20)


def motivo_sem_expediente(d, extras, recesso=True):
    """None se o dia conta; senão, o porquê."""
    if recesso and no_recesso(d):
        return "recesso (20/12 a 20/01)"
    if d.weekday() >= 5:
        return "fim de semana"
    return NACIONAIS.get((d.month, d.day)) or extras.get(d.isoformat())


def proximo_util(d, extras, recesso=True):
    d += timedelta(days=1)
    while motivo_sem_expediente(d, extras, recesso):
        d += timedelta(days=1)
    return d


def calcular(data, dias, extras, uteis=True, diario=True, recesso=True):
    """data: disponibilização no diário (diario=True) ou dia da ciência/intimação.

    Devolve publicação, início, vencimento e os dias que não contaram.
    """
    publicacao = proximo_util(data, extras, recesso) if diario else data
    inicio = proximo_util(publicacao, extras, recesso)
    pulados = []
    if uteis:
        atual, contados = inicio, 1
        while contados < dias:
            atual += timedelta(days=1)
            if m := motivo_sem_expediente(atual, extras, recesso):
                pulados.append((atual, m))
            else:
                contados += 1
    else:
        atual, contados = inicio, 1
        while contados < dias:
            atual += timedelta(days=1)
            if recesso and no_recesso(atual):
                pulados.append((atual, "recesso"))
            else:
                contados += 1
        while motivo_sem_expediente(atual, extras, recesso):  # vencimento sem expediente passa adiante
            atual += timedelta(days=1)
    return {"publicacao": publicacao, "inicio": inicio, "vencimento": atual, "pulados": pulados}
