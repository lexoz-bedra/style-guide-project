"""Проверяет, что audit_docx.py находит каждую ошибку, а заготовка чистая."""
import sys
from pathlib import Path

import pytest
from docx.shared import Mm, Pt

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from audit_docx import audit  # noqa: E402
from gost_docx import add_table, add_text, template  # noqa: E402


def result(document, folder) -> list[str]:
    path = folder / "document.docx"
    document.save(path)
    return audit(path)


def test_template_is_clean(tmp_path):
    assert result(template("Проверка"), tmp_path) == []


def test_structural_heading():
    heading = template("Проверка").paragraphs[-2]
    assert heading.text == "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ"
    assert heading.alignment == 1


def test_margins(tmp_path):
    document = template("Проверка")
    document.sections[0].left_margin = Mm(20)
    assert "поля 20/15/20/20" in result(document, tmp_path)[0]


@pytest.mark.parametrize(("change", "expected"), [
    (lambda p: setattr(p.runs[0].font, "size", Pt(12)), "шрифт"),
    (lambda p: setattr(p.runs[0].font, "name", "Arial"), "шрифт"),
    (lambda p: setattr(p.paragraph_format, "line_spacing", 1.0), "интервал"),
])
def test_format(tmp_path, change, expected):
    document = template("Проверка")
    change(add_text(document, "Обычный абзац."))
    found = result(document, tmp_path)
    assert len(found) == 1 and expected in found[0]


@pytest.mark.parametrize(("text", "expected"), [
    ("Сервис — часть системы.", "длинное тире"),
    ("Сервис - часть системы.", "дефис с пробелами"),
    ('Статус "отправлено".', "прямые кавычки"),
    ("Это еще не всё.", "без «ё»"),
    ("Модуль осуществляет отправку.", "стоп-слово"),
])
def test_text(tmp_path, text, expected):
    document = template("Проверка")
    document.paragraphs[1].runs[0].text = text
    found = result(document, tmp_path)
    assert len(found) == 1 and expected in found[0]


def test_text_inside_table(tmp_path):
    document = template("Проверка")
    document.tables[0].cell(1, 1).paragraphs[0].runs[0].text = "еще"
    assert "без «ё»" in result(document, tmp_path)[0]


def test_missing_reference(tmp_path):
    document = template("Проверка")
    add_table(document, "2", "Без ссылки", [["А"], ["Б"]])
    found = result(document, tmp_path)
    assert len(found) == 1 and "нет ссылки" in found[0]


def test_dot_in_caption(tmp_path):
    document = template("Проверка")
    add_text(document, "Данные приведены в таблицах 2 и 3.")
    add_table(document, "2", "С точкой.", [["А"], ["Б"]])
    found = result(document, tmp_path)
    assert len(found) == 1 and "точка" in found[0]
