"""PDF para imprimir, com o logotipo."""
from datetime import datetime
from io import BytesIO
from pathlib import Path

import pandas as pd
from fpdf import FPDF

ASSETS = Path(__file__).parent / "assets"
AZUL = (0, 40, 90)


class _Folha(FPDF):
    def footer(self):
        self.set_y(-12)
        self.set_font("dejavu", "", 7)
        self.set_text_color(120)
        self.cell(0, 6, f'Impresso em {datetime.now():%d/%m/%Y} · Documento de uso interno · Página {self.page_no()}/{{nb}}',
                  align="C")


def _texto(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if isinstance(v, bool):
        return "Sim" if v else "Não"
    return str(v)


def pdf(titulo, secoes):
    """secoes: lista de (subtítulo, DataFrame ou texto)."""
    largo = any(isinstance(c, pd.DataFrame) and len(c.columns) > 6 for _, c in secoes)
    doc = _Folha(orientation="L" if largo else "P", format="A4")
    doc.add_font("dejavu", "", str(ASSETS / "fonts" / "DejaVuSans.ttf"))
    doc.add_font("dejavu", "B", str(ASSETS / "fonts" / "DejaVuSans-Bold.ttf"))
    doc.set_auto_page_break(True, 16)
    doc.add_page()
    doc.image(str(ASSETS / "logo_horizontal.png"), x=doc.l_margin, y=9, w=52)
    doc.set_y(26)
    doc.set_font("dejavu", "B", 14)
    doc.set_text_color(*AZUL)
    doc.multi_cell(0, 7, titulo, new_x="LMARGIN", new_y="NEXT")
    for subtitulo, conteudo in secoes:
        doc.ln(3)
        if subtitulo:
            doc.set_font("dejavu", "B", 11)
            doc.set_text_color(*AZUL)
            doc.multi_cell(0, 6, subtitulo, new_x="LMARGIN", new_y="NEXT")
        doc.set_text_color(20)
        if isinstance(conteudo, str):
            doc.set_font("dejavu", "", 9)
            doc.multi_cell(0, 5, conteudo, new_x="LMARGIN", new_y="NEXT")
        elif conteudo is None or conteudo.empty:
            doc.set_font("dejavu", "", 9)
            doc.multi_cell(0, 5, "Nada para mostrar.", new_x="LMARGIN", new_y="NEXT")
        else:
            doc.set_font("dejavu", "", 7.5)
            linhas = [[_texto(v)[:400] for v in r] for r in conteudo.itertuples(index=False)]
            larguras = [max(5, min(32, max(len(str(c)), *(len(r[i]) for r in linhas)))) for i, c in enumerate(conteudo.columns)]
            with doc.table(col_widths=larguras, line_height=4, text_align="LEFT") as tabela:
                for dados in [[str(c) for c in conteudo.columns], *linhas]:
                    linha = tabela.row()
                    for v in dados:
                        linha.cell(v)
    return bytes(doc.output())


def excel(planilhas):
    """planilhas: {nome: DataFrame}. Texto que começa como fórmula é neutralizado."""
    saida = BytesIO()
    with pd.ExcelWriter(saida, engine="openpyxl") as w:
        for nome, df in planilhas.items():
            seguro = df.map(lambda v: "'" + v if isinstance(v, str) and v[:1] in "=+-@" else v)
            seguro.to_excel(w, sheet_name=nome[:31], index=False)
    return saida.getvalue()
