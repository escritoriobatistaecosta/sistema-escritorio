"""Formatação automática e endereço pelo CEP."""
import json
import re
import urllib.request

from regras import documento_valido, formatar_cep, formatar_documento, formatar_telefone

FORMATOS = {"cpf_cnpj": formatar_documento, "representante_documento": formatar_documento,
            "telefone": formatar_telefone, "telefone2": formatar_telefone, "whatsapp": formatar_telefone,
            "cep": formatar_cep}
ROTULOS = {"cpf_cnpj": "CPF ou CNPJ", "representante_documento": "CPF do representante"}


def arrumar(dados):
    """Devolve os dados formatados e, se houver, o erro que impede salvar."""
    for nome, rotulo in ROTULOS.items():
        if dados.get(nome) and not documento_valido(dados[nome]):
            return dados, f"{rotulo} inválido: confira os números."
    return {k: FORMATOS[k](v) if v and k in FORMATOS else v for k, v in dados.items()}, None


def buscar_cep(cep):
    """Consulta o ViaCEP (serviço gratuito). Devolve None se não achar."""
    d = re.sub(r"\D", "", cep or "")
    if len(d) != 8:
        return None
    try:
        with urllib.request.urlopen(f"https://viacep.com.br/ws/{d}/json/", timeout=8) as r:
            x = json.load(r)
    except Exception:
        return None
    if x.get("erro"):
        return None
    achado = {"cep": formatar_cep(d), "endereco": x.get("logradouro"), "bairro": x.get("bairro"),
              "cidade": x.get("localidade"), "estado": x.get("uf"), "pais": "Brasil"}
    return {k: v for k, v in achado.items() if v}
