#!/usr/bin/env python3
"""Создаёт заготовку документа DOCX с оформлением по стайлгайду и ГОСТ.

Запуск: python3 scripts/gost_docx.py новый-документ.docx "Название документа"

В заготовке заданы поля 30/15/20/20 мм, Times New Roman 14 пт, интервал 1,5,
отступ 1,25 см, номера страниц, пример таблицы с подписью и список источников.
Готовый файл проходит проверку audit_docx.py без замечаний.
"""
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH as ALIGN
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

FONT, SIZE = "Times New Roman", Pt(14)


def set_font(style) -> None:
    style.font.name, style.font.size = FONT, SIZE
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for theme in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn(f"w:{theme}"), None)
    for script in ("ascii", "hAnsi", "eastAsia", "cs"):
        fonts.set(qn(f"w:{script}"), FONT)


def new_document():
    document = Document()
    section = document.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin, section.right_margin = Mm(30), Mm(15)
    section.top_margin = section.bottom_margin = Mm(20)
    normal = document.styles["Normal"]
    set_font(normal)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(0)
    for level in (1, 2, 3):
        style = document.styles[f"Heading {level}"]
        set_font(style)
        style.font.bold, style.font.color.rgb = True, RGBColor(0, 0, 0)
        style.paragraph_format.first_line_indent = Cm(1.25)
        style.paragraph_format.space_before = style.paragraph_format.space_after = Pt(0)
    page_number(section.footer.paragraphs[0])
    return document


def page_number(paragraph) -> None:
    paragraph.alignment = ALIGN.CENTER
    run = paragraph.add_run()
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            element = OxmlElement("w:fldChar")
            element.set(qn("w:fldCharType"), kind)
        else:
            element = OxmlElement("w:instrText")
            element.text = text
        run._r.append(element)


def add_text(document, text: str):
    paragraph = document.add_paragraph(text)
    paragraph.alignment = ALIGN.JUSTIFY
    paragraph.paragraph_format.first_line_indent = Cm(1.25)
    return paragraph


def add_structural_heading(document, text: str):
    """Добавляет структурный заголовок: прописными, по центру, без номера (ТР-08)."""
    heading = document.add_heading(text.upper(), level=1)
    heading.alignment = ALIGN.CENTER
    heading.paragraph_format.first_line_indent = Cm(0)
    return heading


def add_table(document, number: str, title: str, rows: list[list[str]]):
    """Добавляет таблицу с подписью сверху. Первая строка – заголовок."""
    caption = document.add_paragraph(f"Таблица {number} – {title}")
    caption.paragraph_format.keep_with_next = True
    table = document.add_table(rows=len(rows), cols=len(rows[0]), style="Table Grid")
    for row, values in zip(table.rows, rows):
        for cell, value in zip(row.cells, values):
            cell.text = value
            cell.paragraphs[0].paragraph_format.line_spacing = 1.0
    for cell in table.rows[0].cells:
        cell.paragraphs[0].runs[0].bold = True
    return table


def add_figure(document, image: str, number: str, title: str) -> None:
    """Добавляет рисунок с подписью снизу."""
    picture = document.add_paragraph()
    picture.alignment = ALIGN.CENTER
    picture.paragraph_format.keep_with_next = True
    picture.add_run().add_picture(image, width=Mm(160))
    document.add_paragraph(f"Рисунок {number} – {title}").alignment = ALIGN.CENTER


def template(title: str):
    document = new_document()
    document.add_heading(title, level=1)
    add_text(document, "Введение: для кого документ и какую задачу он решает.")
    document.add_heading("1 Название раздела", level=1)
    add_text(document, "Пример оформления таблицы приведён в таблице 1.")
    add_table(document, "1", "Название таблицы", [["Показатель", "Значение"], ["Пример", "15 мс"]])
    add_structural_heading(document, "Список использованных источников")
    add_text(document, "1. Описание источника по ГОСТ Р 7.0.100–2018.")
    return document


def main() -> int:
    if len(sys.argv) != 3:
        print("Укажите имя файла DOCX и название документа.")
        return 2
    template(sys.argv[2]).save(sys.argv[1])
    print(f"Создан файл {sys.argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
