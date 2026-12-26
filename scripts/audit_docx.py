#!/usr/bin/env python3
"""Проверяет документы DOCX по правилам стайлгайда и ГОСТ.

Запуск: python3 scripts/audit_docx.py файл.docx [ещё.docx ...]

Проверяются:
- поля страницы 30/15/20/20 мм (в альбомных разделах поля повёрнуты);
- шрифт Times New Roman 14 пт и интервал 1,5 в основном тексте;
- ссылка в тексте до каждой таблицы, рисунка и листинга;
- отсутствие точки в конце подписи;
- тире, кавычки, буква «ё» и стоп-слова (правила берутся из соседних скриптов).

Не проверяются: код (моноширинный шрифт), текст в «ёлочках», оглавление
и список источников. Код выхода 1, если найдены замечания.
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.table import Table
from docx.text.paragraph import Paragraph

from check_stopwords import PATTERN as STOPWORDS
from check_style import YO
from check_typography import CHECKS as TYPOGRAPHY

MARGINS = (30, 15, 20, 20)            # левое, правое, верхнее, нижнее
# Альбомный лист подшивают верхним краем, поэтому 30 мм остаются со стороны
# подшивки: сверху, а не слева.
LANDSCAPE = (20, 20, 30, 15)
FONT, SIZE, SPACING = "Times New Roman", 14, 1.5
MONOSPACE = {"Courier New", "Consolas", "Courier", "Menlo"}
QUOTED = re.compile(r"«[^»]*»|„[^“]*“|https?://\S+")
LABEL = r"((?:[А-Я]\.)?\d+(?:\.\d+)*)"
CAPTION = re.compile(rf"^(Таблица|Рисунок|Листинг)\s+{LABEL}\s+[–—-]\s+\S")
STEMS = {"Таблица": "таблиц", "Рисунок": "рисун", "Листинг": "листинг"}
SOURCES = re.compile(r"^(?:\d+\s+)?список (?:использованн\w+ )?(?:источников|литературы)", re.IGNORECASE)


def inherited(paragraph, getter):
    """Возвращает значение из стиля абзаца или из его родителей."""
    style = paragraph.style
    while style is not None:
        value = getter(style)
        if value is not None:
            return value
        style = style.base_style
    return None


def run_font(paragraph, run) -> tuple:
    name = run.font.name or inherited(paragraph, lambda s: s.font.name)
    size = run.font.size or inherited(paragraph, lambda s: s.font.size)
    return name, size.pt if size else None


def is_code(paragraph) -> bool:
    runs = [run for run in paragraph.runs if run.text.strip()]
    return bool(runs) and all(run_font(paragraph, run)[0] in MONOSPACE for run in runs)


def text_without_code(paragraph) -> str:
    return "".join(" " if run_font(paragraph, run)[0] in MONOSPACE else run.text for run in paragraph.runs)


def table_paragraphs(table):
    seen = set()
    for row in table.rows:
        for cell in row.cells:
            if cell._tc not in seen:
                seen.add(cell._tc)
                yield from cell.paragraphs
                for nested in cell.tables:
                    yield from table_paragraphs(nested)


def blocks(document):
    """Абзацы документа по порядку: пара (абзац, находится ли он в таблице)."""
    for block in document.iter_inner_content():
        if isinstance(block, Table):
            for paragraph in table_paragraphs(block):
                yield paragraph, True
        elif isinstance(block, Paragraph):
            yield block, False


def check_margins(document) -> list[str]:
    found = []
    for number, section in enumerate(document.sections, 1):
        sides = (section.left_margin, section.right_margin, section.top_margin, section.bottom_margin)
        actual = tuple(round(side.mm) for side in sides)
        expected = LANDSCAPE if section.orientation == WD_ORIENT.LANDSCAPE else MARGINS
        if actual != expected:
            found.append(f"раздел {number}: поля {'/'.join(map(str, actual))} мм вместо {'/'.join(map(str, expected))}")
    return found


def check_format(paragraph) -> list[str]:
    """Шрифт и интервал обычного абзаца: выравнивание по ширине, не заголовок."""
    found = []
    for run in paragraph.runs:
        name, size = run_font(paragraph, run)
        if not run.text.strip() or name in MONOSPACE:
            continue
        if name not in (None, FONT) or size not in (None, SIZE):
            found.append(f"шрифт {name} {size} вместо {FONT} {SIZE}")
            break
    spacing = paragraph.paragraph_format.line_spacing
    if spacing is None:
        spacing = inherited(paragraph, lambda s: s.paragraph_format.line_spacing)
    if isinstance(spacing, float) and abs(spacing - SPACING) > 0.01:
        found.append(f"интервал {spacing} вместо {SPACING}")
    return found


def check_text(text: str) -> list[str]:
    found = []
    clean = QUOTED.sub(" § ", re.sub(r"^\s*[-–]\s+", "", text))
    for pattern, message in TYPOGRAPHY:
        if pattern.search(clean):
            found.append(message)
    for pattern, replacement in YO:
        for match in pattern.finditer(clean):
            found.append(f"«{match.group(0)}» без «ё»: «{pattern.sub(replacement, match.group(0))}»")
    found += [f"стоп-слово «{match.group(0)}»" for match in STOPWORDS.finditer(clean)]
    return found


def mentioned(kind: str, label: str, text: str) -> bool:
    """Есть ли в тексте ссылка вида «в таблице 3», «на рисунках 2 и 3», «таблицы 4–6»."""
    for match in re.finditer(rf"{STEMS[kind]}\w*\s+({LABEL}(?:\s*(?:,|и|–|-)\s*{LABEL})*)", text, re.IGNORECASE):
        listed = match.group(1)
        if label in re.findall(r"(?:[А-Я]\.)?\d+(?:\.\d+)*", listed):
            return True
        for first, last in re.findall(r"(\d+)\s*[–-]\s*(\d+)", listed):
            if label.isdigit() and int(first) <= int(label) <= int(last):
                return True
    return False


def audit(path: Path) -> list[str]:
    document = Document(str(path))
    found = check_margins(document)
    before = []                       # текст, накопленный до текущей подписи
    last_seen = {}                    # где подпись с таким номером была раньше
    in_sources = False
    for paragraph, in_table in blocks(document):
        text = paragraph.text.strip()
        style = paragraph.style.name.lower()
        if not text or style.startswith("toc") or is_code(paragraph):
            continue
        heading = style.startswith("heading") or style.startswith("заголовок")
        if not in_table:
            if SOURCES.match(text):
                in_sources = True
            elif in_sources and (heading or text.lower().startswith("приложение")):
                in_sources = False
        place = f"«{text[:50]}{'…' if len(text) > 50 else ''}»"
        caption = None if in_table else CAPTION.match(text)
        if caption:
            key = caption.groups()
            # В приложениях нумерация может начинаться заново, поэтому ссылка
            # ищется после предыдущей подписи с тем же номером.
            if not mentioned(*key, "\n".join(before[last_seen.get(key, 0):])):
                found.append(f"{place}: нет ссылки в тексте до подписи")
            last_seen[key] = len(before)
            if text.endswith("."):
                found.append(f"{place}: точка в конце подписи")
        else:
            before.append(text)
            if not in_table and not heading and paragraph.alignment == 3:
                found += [f"{place}: {message}" for message in check_format(paragraph)]
        if not in_sources:
            found += [f"{place}: {message}" for message in check_text(text_without_code(paragraph))]
    return found


def main() -> int:
    paths = [Path(argument) for argument in sys.argv[1:]]
    if not paths:
        print("Укажите хотя бы один файл DOCX.")
        return 2
    total = 0
    for path in paths:
        problems = audit(path)
        total += len(problems)
        print(f"{path.name}: замечаний {len(problems)}")
        for problem in problems:
            print(f"  - {problem}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
