"""Gera em Word os termos das seções 12, 13 e 14 do manual, já preenchidos."""
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

LOGO = str(Path(__file__).parent / "assets" / "logo.png")
BRANCO = "_" * 40


def _base(titulo):
    doc = Document()
    for s in doc.sections:
        s.page_height, s.page_width = Cm(29.7), Cm(21)
        s.top_margin = s.bottom_margin = Cm(2)
        s.left_margin = s.right_margin = Cm(2.5)
    estilo = doc.styles["Normal"]
    estilo.font.name, estilo.font.size = "Calibri", Pt(11)
    doc.add_picture(LOGO, width=Cm(5))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_heading(titulo, level=1).alignment = WD_ALIGN_PARAGRAPH.CENTER
    return doc


def _texto(doc, *paragrafos):
    for p in paragrafos:
        doc.add_paragraph(p).alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def _linhas(doc, *rotulos):
    for r in rotulos:
        doc.add_paragraph(f"{r}: {BRANCO}")


def _bytes(doc):
    saida = BytesIO()
    doc.save(saida)
    return saida.getvalue()


def veracidade(p):
    doc = _base("Declaração de veracidade das informações e dos documentos entregues")
    _texto(doc,
           f"Eu, {p.get('nome') or BRANCO}, portador(a) do RG nº {p.get('rg') or BRANCO} e CPF/CNPJ nº "
           f"{p.get('cpf_cnpj') or BRANCO}, na condição de cliente ou representante do cliente {BRANCO}, declaro, "
           "para os fins necessários, que as informações prestadas ao escritório de advocacia e os documentos "
           "entregues por mim são verdadeiros, completos conforme meu conhecimento e correspondem aos fatos por mim relatados.",
           "Declaro que informei todos os fatos relevantes de que tenho conhecimento, inclusive aqueles que possam ser "
           "desfavoráveis aos meus interesses. Declaro também que comuniquei a existência de processos, acordos, "
           "notificações, pagamentos, documentos, prazos, compromissos e contatos relacionados ao caso.",
           "Reconheço que a omissão de informações, a apresentação de documento incompleto, adulterado ou falso, ou a "
           "prestação de informação incorreta pode prejudicar a análise jurídica, a elaboração de peças, o cumprimento "
           "de prazos e a condução da demanda.",
           "Comprometo-me a informar imediatamente qualquer alteração nos fatos, nos meus dados pessoais, nos meus "
           "contatos, nos documentos apresentados ou na situação do caso.",
           "Declaro que fui orientado(a) a entregar documentos legíveis e a informar se algum documento é cópia, "
           "fotografia, captura de tela, reprodução digital ou original.",
           "Autorizo o escritório a utilizar as informações e os documentos fornecidos para a análise, orientação, defesa "
           "dos meus interesses e execução dos serviços jurídicos contratados, observados os deveres profissionais e as "
           "regras aplicáveis ao tratamento e à guarda das informações.",
           "Esta declaração não substitui o contrato de honorários nem altera os serviços, valores, prazos ou "
           "responsabilidades nele previstos.")
    _linhas(doc, "Local", "Data", "Nome do cliente ou representante", "CPF/CNPJ", "Assinatura")
    for n in (1, 2):
        doc.add_heading(f"Testemunha {n}", level=3)
        _linhas(doc, "Nome", "CPF", "Assinatura")
    return _bytes(doc)


def recebimento(p, documentos):
    doc = _base("Declaração de recebimento e conferência de documentos")
    _texto(doc,
           "Declaro que entreguei ao escritório os documentos relacionados nesta ficha e que fui informado(a) sobre os "
           "documentos que ainda estão faltando.",
           "Declaro também que recebi orientação sobre a necessidade de providenciar os documentos faltantes e sobre a "
           "possibilidade de a falta de documentos dificultar ou impedir a adoção de determinadas medidas.")
    for titulo, situacoes, colunas in (
            ("Documentos entregues", ("Entregue", "Devolvido"),
             (("Documento", "descricao"), ("Original/cópia", "formato"), ("Data", "entregue_em"), ("Meio", "meio_entrega"))),
            ("Documentos faltantes", ("Faltante",),
             (("Documento", "descricao"), ("Solicitado em", "pedido_em"), ("Prazo", "prazo_entrega"), ("Consequência", "consequencia")))):
        doc.add_heading(titulo, level=2)
        itens = [d for d in documentos if d["situacao"] in situacoes]
        if not itens:
            doc.add_paragraph("Nenhum.")
            continue
        tabela = doc.add_table(rows=1, cols=len(colunas))
        tabela.style = "Light Grid Accent 1"
        for i, (nome, _) in enumerate(colunas):
            tabela.rows[0].cells[i].text = nome
        for d in itens:
            celulas = tabela.add_row().cells
            for i, (_, campo) in enumerate(colunas):
                v = str(d.get(campo) or "")
                celulas[i].text = "/".join(reversed(v.split("-"))) if campo.endswith(("_em", "entrega")) and len(v) == 10 and v[4:5] == "-" else v
    doc.add_paragraph()
    _linhas(doc, "Local", "Data")
    doc.add_paragraph(f"Cliente: {p.get('nome') or BRANCO}")
    _linhas(doc, "Assinatura", "Responsável pelo recebimento", "Assinatura")
    return _bytes(doc)


def protocolo(p, caso):
    doc = _base("Termo de ciência sobre protocolo")
    feito = bool(caso.get("numero_processo"))
    pendencias = " ".join([caso.get("pendencia_protocolo") or "", *(caso.get("preparacao") or [])]).lower()
    doc.add_paragraph(f"Demanda: {caso['titulo']}")
    for marcado, frase in (
            (not feito, "Fui informado(a) de que a demanda ainda não foi protocolada."),
            (not feito and "documento" in pendencias, "Fui informado(a) de que o protocolo depende da entrega de documentos."),
            (not feito and ("contrato" in pendencias or "assinatura" in pendencias), "Fui informado(a) de que o protocolo depende da assinatura do contrato."),
            (not feito and "custas" in pendencias, "Fui informado(a) de que o protocolo depende do pagamento de custas ou despesas."),
            (feito, "Fui informado(a) de que a demanda já foi protocolada.")):
        doc.add_paragraph(f"({'X' if marcado else '  '}) {frase}")
    data = caso.get("data_protocolo")
    doc.add_paragraph(f"Número do processo, se já protocolado: {caso.get('numero_processo') or BRANCO}")
    doc.add_paragraph(f"Data do protocolo: {'/'.join(reversed(data.split('-'))) if data else BRANCO}")
    _linhas(doc, "Observações", "Local e data")
    doc.add_paragraph(f"Cliente: {p.get('nome') or BRANCO}")
    _linhas(doc, "Assinatura do cliente")
    return _bytes(doc)
