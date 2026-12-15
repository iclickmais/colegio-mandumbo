"""Geração do comprovativo PDF de um pedido de matrícula (sem dados sensíveis)."""
from __future__ import annotations

from datetime import datetime

from fpdf import FPDF

from .constantes import ESTADOS


def _texto(valor: object) -> str:
    """As fontes base do PDF só cobrem Latin-1: substitui o resto por «?»."""
    return str(valor if valor not in (None, "") else "-").encode("latin-1", "replace").decode("latin-1")


def _data(iso: str | None) -> str:
    if not iso:
        return "-"
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y")
    except ValueError:
        return str(iso)[:10]


def gerar_comprovativo(matricula: dict) -> bytes:
    pdf = FPDF(format="A4")
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Cabeçalho
    pdf.set_fill_color(11, 59, 44)
    pdf.rect(0, 0, 210, 42, style="F")
    pdf.set_text_color(246, 196, 69)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_xy(15, 12)
    pdf.cell(0, 9, "Colégio Mandumbo")
    pdf.set_text_color(250, 246, 236)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_xy(15, 23)
    pdf.cell(0, 5, "Estrada Direita da Samba - Luanda, Angola")
    pdf.set_xy(15, 28)
    pdf.cell(0, 5, "923 303 464  |  WhatsApp +244 923 296 438")

    pdf.set_text_color(21, 34, 28)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_xy(15, 52)
    pdf.cell(0, 8, "Comprovativo de pedido de matrícula")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(15, 60)
    pdf.cell(0, 5, _texto("Documento gerado automaticamente pelo site do Colégio Mandumbo."))

    # Caixa do protocolo
    pdf.set_draw_color(234, 91, 42)
    pdf.set_line_width(0.8)
    pdf.rect(15, 71, 180, 20)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_xy(20, 75)
    pdf.cell(0, 5, "Protocolo")
    pdf.set_font("Courier", "B", 16)
    pdf.set_xy(20, 80)
    pdf.cell(0, 6, _texto(matricula.get("protocolo")))

    # Dados
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(90, 101, 94)
    y = 101
    linhas = [
        ("Aluno", matricula.get("aluno_nome")),
        ("Data de nascimento", _data(matricula.get("data_nascimento"))),
        ("Classe", matricula.get("classe")),
        ("Turno", matricula.get("turno")),
        ("Ano letivo", matricula.get("ano_letivo")),
        ("Encarregado de educação", matricula.get("encarregado_nome")),
        ("Telefone", matricula.get("telefone")),
        ("Estado do pedido", ESTADOS.get(matricula.get("estado", ""), matricula.get("estado"))),
        ("Data do pedido", _data(matricula.get("criado_em"))),
    ]
    for rotulo, valor in linhas:
        pdf.set_text_color(90, 101, 94)
        pdf.set_xy(15, y)
        pdf.cell(65, 7, _texto(rotulo))
        pdf.set_text_color(21, 34, 28)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_xy(80, y)
        pdf.cell(115, 7, _texto(valor))
        pdf.set_font("Helvetica", "", 10)
        pdf.set_draw_color(230, 226, 214)
        pdf.set_line_width(0.2)
        pdf.line(15, y + 8, 195, y + 8)
        y += 11

    # Nota
    pdf.set_xy(15, y + 6)
    pdf.set_fill_color(242, 234, 216)
    pdf.rect(15, y + 4, 180, 26, style="F")
    pdf.set_text_color(90, 101, 94)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_xy(19, y + 8)
    pdf.multi_cell(
        172,
        5,
        _texto(
            "Este documento confirma apenas a submissão do pedido de matrícula. "
            "A vaga e a matrícula ficam concluídas após a análise e confirmação da secretaria, "
            "que contactará o encarregado pelo telefone indicado."
        ),
    )
    pdf.set_xy(19, y + 20)
    pdf.cell(0, 5, _texto("Guarde este comprovativo. Pode consultar o estado no site com o protocolo e o telefone."))

    pdf.set_auto_page_break(auto=False)
    pdf.set_y(-25)
    pdf.set_draw_color(11, 59, 44)
    pdf.set_line_width(0.4)
    pdf.line(15, pdf.get_y(), 195, pdf.get_y())
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(90, 101, 94)
    pdf.cell(0, 5, _texto("Colégio Mandumbo - Luanda, Angola - https://colegiomandumbo.vercel.app"))
    pdf.ln(4)
    pdf.cell(0, 5, _texto(f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}"))

    return bytes(pdf.output())
