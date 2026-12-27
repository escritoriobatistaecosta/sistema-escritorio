"""Consulta o Diário de Justiça Eletrônico Nacional (DJEN) e o DataJud. Só biblioteca padrão."""
import html
import json
import re
import urllib.parse
import urllib.request

DJEN = "https://comunicaapi.pje.jus.br/api/v1/comunicacao"
DATAJUD = "https://api-publica.datajud.cnj.jus.br"
ESTADOS = ["ac", "al", "ap", "am", "ba", "ce", "dft", "es", "go", "ma", "mt", "ms", "mg", "pa", "pb", "pr", "pe",
           "pi", "rj", "rn", "rs", "ro", "rr", "sc", "se", "sp", "to"]


def _json(pedido):
    with urllib.request.urlopen(pedido, timeout=30) as r:
        return json.load(r)


def texto_limpo(t):
    t = re.sub(r"<(br|/p|/div|/tr)[^>]*>", "\n", t or "", flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", t)).strip()[:20000]


def buscar_djen(numero_oab, uf, inicio, fim):
    """Publicações em nome de uma OAB entre duas datas (AAAA-MM-DD)."""
    achadas = []
    for pagina in range(1, 21):
        consulta = urllib.parse.urlencode({
            "numeroOab": re.sub(r"\D", "", numero_oab), "ufOab": uf.strip().upper(),
            "dataDisponibilizacaoInicio": inicio, "dataDisponibilizacaoFim": fim,
            "pagina": pagina, "itensPorPagina": 100})
        itens = _json(urllib.request.Request(f"{DJEN}?{consulta}", headers={
            "Accept": "application/json", "User-Agent": "sistema-escritorio/1.0"})).get("items") or []
        for x in itens:
            ident = x.get("id") or x.get("hash")
            data = x.get("data_disponibilizacao") or x.get("datadisponibilizacao") or ""
            if "/" in data:
                data = "-".join(reversed(data.split("/")))
            if ident and data:
                achadas.append({
                    "comunicacao_id": str(ident), "data_disponibilizacao": data[:10],
                    "numero_processo": x.get("numeroprocessocommascara") or x.get("numero_processo"),
                    "tribunal": x.get("siglaTribunal"), "orgao": x.get("nomeOrgao"),
                    "tipo": x.get("tipoComunicacao"), "texto": texto_limpo(x.get("texto")), "link": x.get("link")})
        if len(itens) < 100:
            break
    return achadas


def tribunal_do_numero(numero):
    """Do número único do CNJ (NNNNNNN-DD.AAAA.J.TR.OOOO) tira o índice do DataJud."""
    d = re.sub(r"\D", "", numero or "")
    if len(d) != 20:
        return None
    justica, tr = d[13], int(d[14:16])
    if justica == "8" and 1 <= tr <= 27:
        return "tj" + ESTADOS[tr - 1]
    if justica == "4" and 1 <= tr <= 6:
        return f"trf{tr}"
    if justica == "5":
        return "tst" if tr == 0 else f"trt{tr}" if tr <= 24 else None
    return "stj" if justica == "3" else None


def buscar_datajud(numero, chave):
    """Movimentações de um processo público. Devolve [] se não houver."""
    tribunal = tribunal_do_numero(numero)
    if not tribunal:
        return []
    pedido = urllib.request.Request(
        f"{DATAJUD}/api_publica_{tribunal}/_search",
        data=json.dumps({"query": {"match": {"numeroProcesso": re.sub(r"\D", "", numero)}}}).encode(),
        headers={"Authorization": f"APIKey {chave}", "Content-Type": "application/json"})
    saida = {}
    for hit in _json(pedido).get("hits", {}).get("hits", []):
        processo = hit.get("_source", {})
        if processo.get("nivelSigilo"):
            continue
        for m in processo.get("movimentos") or []:
            extra = ", ".join(c.get("nome", "") for c in m.get("complementosTabelados") or [] if c.get("nome"))
            nome = m.get("nome", "") + (f" ({extra})" if extra else "")
            if m.get("dataHora") and nome:
                saida[(m["dataHora"], m.get("codigo") or 0, nome)] = None
    return [{"data_hora": d, "codigo": c, "nome": n} for d, c, n in saida]
