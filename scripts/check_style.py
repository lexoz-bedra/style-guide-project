#!/usr/bin/env python3
"""Проверяет правила стиля, которые можно найти по тексту и структуре файла.

Уровень совпадает с уровнем обязательности правила:
- «Обязательно» – ошибка, код выхода 1;
- «Рекомендуется» – предупреждение, код выхода 0 (в GitHub Actions
  показывается аннотацией на строке).

Правила: ОП-01, ОП-04 – ОП-08, СТ-02, СТ-03, СТ-09, СТ-13, ПР-06, ОФ-01, ОФ-03,
МД-06, МД-08, МД-09, СЛ-02, СЛ-03, ДТ-05, ДТ-07. Список терминов лежит в scripts/terms.txt.

Не проверяются: блоки кода, текст в обратных кавычках и в «ёлочках»,
строки с примерами «Неверно», строки примечаний (`!!!`).
"""
import os
import re
import sys
from pathlib import Path

ERROR, WARNING = "error", "warning"

SKIPPED = re.compile(r"`[^`]*`|«[^»]*»|„[^“]*“|\]\([^)]*\)")
LIST_MARKER = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+(?:\[[ x]\]\s+)?")
WORD = re.compile(r"[\w-]+")

POLITE = re.compile(r"\b(Вы|Вас|Вам|Вами|Ваш(?:а|е|и|у|его|ей|ему|им|ем|их|ими|ою|ой|ого)?)\b")
LINE_START = re.compile(r"^[\s>#|*_]*$")
SENTENCE_START = re.compile(r"(?:^|[.!?…]\s+|\|\s*)[*_]*$")
WE = re.compile(r"\b(?:[Мм]ы|[Нн]ам|[Нн]ас|[Нн]аш\w*)\b")
YOU = re.compile(r"\b(?:[Вв]ы|[Вв]ам|[Вв]ас|[Вв]аш\w*)\b")

WEAK = re.compile(r"\b(быстр\w*|удобн\w*|надёжн\w*|интуитивн\w*|эффективн\w*)\b", re.IGNORECASE)
SENTENCE_END = re.compile(r"(?<=[.!?…])\s+")

YO = [
    (re.compile(r"\b([Ее])е\b"), r"\1ё"),
    (re.compile(r"\b([Ее])ще\b"), r"\1щё"),
    (re.compile(r"\b(отч|Отч|уч|Уч|расч|Расч)е(т(?:а|у|ом|е|ы|ов|ам|ами|ах)?)\b"), r"\1ё\2"),
    (re.compile(r"\b(объ|Объ|при|При)е(м(?:а|у|ом|е|ы|ов)?)\b"), r"\1ё\2"),
    (re.compile(r"\b([Оо]пре?дел)е(н(?:н\w*)?)\b"), r"\1ё\2"),
    (re.compile(r"\b([Чч])етк(ий|ая|ое|ие|ого|ую|ом|им|их|о|ость|ости)\b"), r"\1ётк\2"),
]
EXCLAIM = re.compile(r"(?<!\[)!(?!\[)|…|\.\.\.")
CAPTION = re.compile(r"^(?:Таблица|Рисунок)\s+\d+\s+[–-]\s+.*\.\s*$")
BIG_NUMBER = re.compile(r"(?<![\w.,/:-])\d{5,}(?![\w.,/:-])")
BAD_DATE = re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b|\b\d{1,2}\s?(?:am|pm|AM|PM)\b")
BAD_INTERVAL = re.compile(r"\b\d{1,2}:\d{2}\s?-\s?\d{1,2}:\d{2}\b")
BAD_UNIT = re.compile(r"\d(?:МБ|КБ|ГБ|ТБ|Мб|Кб|Гб|мс|кг|км|см|мм)\b|\d\s+%")
BLOCKQUOTE_NOTE = re.compile(r"^>\s*\**(?:Примечание|Внимание|Важно|Совет|Предупреждение)")
FILE_NAME = re.compile(r"^[a-z0-9-]+$")

LINK_TEXT = re.compile(r"(?<!!)\[([^\]]*)\]\([^)]*\)")
BAD_LINK_TEXT = {"здесь", "тут", "ссылка", "по ссылке", "эта ссылка", "перейдите", "подробнее", "читать далее", "ещё", "link", "here", "click here"}
CODE_SPAN = re.compile(r"`[^`]*`")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2B06\u2705\u274C]")
MAX_SENTENCE = 25
MAX_PARENTHESES = 8
MAX_HEADING = 8


def load_terms(scripts_dir: Path) -> list[tuple[re.Pattern, str, str]]:
    terms = []
    path = scripts_dir / "terms.txt"
    if not path.exists():
        return terms
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        bad, good, rule = (part.strip() for part in line.split("|"))
        terms.append((re.compile(r"(?<![\w./-])" + re.escape(bad) + r"(?![\w./-])"), good, rule))
    return terms


def clean(line: str) -> str:
    return SKIPPED.sub(" § ", LIST_MARKER.sub("", line))


def is_plain(line: str) -> bool:
    return bool(line.strip()) and not line.startswith((" ", "\t", "#", ">", "|", "-", "*", "+", "!", "`", "<", "~")) \
        and not re.match(r"\d+\.\s", line) and not re.match(r"[\[(]", line)


def check_text_line(number: int, line: str, terms, found: list) -> None:
    text = clean(line)
    is_heading = line.lstrip().startswith("#")
    is_table = line.lstrip().startswith("|")

    for match in POLITE.finditer(text):
        before = text[: match.start()]
        if not (LINE_START.match(before) or SENTENCE_START.search(before)):
            found.append((ERROR, number, f"«{match.group(0)}» с прописной не в начале предложения: пишите «вы» со строчной (СТ-02)"))

    for pattern, replacement in YO:
        for match in pattern.finditer(text):
            found.append((ERROR, number, f"«{match.group(0)}» без «ё»: пишите «{pattern.sub(replacement, match.group(0))}» (ОП-01)"))

    if CAPTION.match(line.strip()):
        found.append((ERROR, number, "точка в конце подписи (ОП-04)"))
    for match in BIG_NUMBER.finditer(text):
        found.append((ERROR, number, f"число «{match.group(0)}» без разделения на разряды: пишите «15 000» (ОП-06)"))
    for match in BAD_DATE.finditer(text):
        found.append((ERROR, number, f"дата или время «{match.group(0)}»: пишите «20.12.2026» и 24-часовой формат (ОП-07)"))
    for match in BAD_INTERVAL.finditer(text):
        found.append((ERROR, number, f"интервал времени «{match.group(0)}»: между значениями нужно тире «–» (ОП-07)"))
    for match in BAD_UNIT.finditer(text):
        found.append((ERROR, number, f"единица измерения «{match.group(0)}»: число и единицу разделяет пробел, знак процента пишут слитно (ОП-08)"))
    for bad, good, rule in terms:
        for match in bad.finditer(text):
            found.append((ERROR, number, f"«{match.group(0)}»: пишите «{good}» ({rule})"))

    if is_heading:
        title = re.sub(r"^[#\s]*(?:[А-Я]{2}-\d+\.\s*)?", "", text)
        words = len(WORD.findall(title))
        if words > MAX_HEADING:
            found.append((WARNING, number, f"заголовок из {words} слов: сократите до {MAX_HEADING} (ОФ-03)"))
        return
    if is_table:
        return

    for match in EXCLAIM.finditer(text):
        found.append((WARNING, number, "восклицательный знак или многоточие вне цитаты интерфейса (ОП-05)"))
    for sentence in SENTENCE_END.split(text):
        words = len([w for w in WORD.findall(sentence) if w != "§"])
        if words > MAX_SENTENCE:
            found.append((WARNING, number, f"предложение из {words} слов: разбейте, ориентир 15–20 (СТ-09)"))
        if not re.search(r"\d", sentence):
            for match in WEAK.finditer(sentence):
                found.append((WARNING, number, f"«{match.group(0)}» без числа в предложении: добавьте измеримое значение или объясните, что имеется в виду (ПР-06)"))
    for match in re.finditer(r"\(([^)]*)\)", text):
        words = len(WORD.findall(match.group(1)))
        if words > MAX_PARENTHESES:
            found.append((WARNING, number, f"в скобках {words} слов: вынесите в отдельное предложение (СТ-13)"))


def check_file(path: Path, terms) -> list[tuple[str, int, str]]:
    found: list[tuple[str, int, str]] = []
    lines = path.read_text(encoding="utf-8").splitlines()
    fence = None
    skipped_flags = []
    for line in lines:
        stripped = line.lstrip()
        opening = re.match(r"(`{3,}|~{3,})", stripped)
        if opening and fence is None:
            fence = opening.group(1)
            skipped_flags.append(True)
            continue
        if fence is not None:
            closing = re.match(r"(`{3,}|~{3,})\s*$", stripped)
            if closing and closing.group(1)[0] == fence[0] and len(closing.group(1)) >= len(fence):
                fence = None
            skipped_flags.append(True)
            continue
        skipped_flags.append(stripped.startswith(("**Неверно", "!!!")))

    first_we = None
    has_you = False
    h1_seen = False
    for index, line in enumerate(lines):
        number = index + 1
        if skipped_flags[index]:
            continue
        check_text_line(number, line, terms, found)
        text = clean(line)
        if first_we is None and WE.search(text):
            first_we = number
        has_you = has_you or bool(YOU.search(text))
        bare = CODE_SPAN.sub("", line)
        for match in LINK_TEXT.finditer(bare):
            if match.group(1).strip().lower().rstrip(".:") in BAD_LINK_TEXT:
                found.append((ERROR, number, f"текст ссылки «{match.group(1)}» непонятен без контекста: опишите, куда ведёт ссылка (ДТ-05)"))
        for match in EMOJI.finditer(bare):
            found.append((WARNING, number, f"эмодзи «{match.group(0)}» вместо слова: замените текстом (ДТ-07)"))
        if BLOCKQUOTE_NOTE.match(line):
            found.append((WARNING, number, "примечание цитатой: используйте блок `!!! note` (МД-08)"))
        if is_plain(line) and index + 1 < len(lines) and not skipped_flags[index + 1] and is_plain(lines[index + 1]):
            found.append((WARNING, number + 1, "абзац перенесён на новую строку: пишите абзац одной строкой (МД-06)"))
        if not h1_seen and line.startswith("# "):
            h1_seen = True
            following = next((item for item in lines[index + 1:] if item.strip()), "")
            if following.startswith("#"):
                found.append((ERROR, number, "после заголовка нет введения: добавьте 1–4 предложения (ОФ-01)"))
    if first_we is not None and has_you:
        found.append((WARNING, first_we, "в файле есть и «мы», и «вы»: не смешивайте (СТ-03)"))
    return found


def check_names(root: Path) -> list[tuple[Path, str]]:
    problems = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        parts = list(relative.parts[:-1]) + [relative.stem if path.is_file() else relative.name]
        for part in parts:
            if not FILE_NAME.match(part):
                problems.append((path, f"имя «{relative}»: только строчные латинские буквы, цифры и дефис (МД-09)"))
                break
    return problems


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "docs")
    terms = load_terms(Path(__file__).parent)
    github = os.environ.get("GITHUB_ACTIONS") == "true"
    errors = 0
    messages = []
    for path in sorted(root.rglob("*.md")):
        for level, number, message in check_file(path, terms):
            messages.append((level, path, number, message))
    for path, message in check_names(root):
        messages.append((ERROR, path, 1, message))
    for level, path, number, message in messages:
        if level == ERROR:
            errors += 1
        if github:
            print(f"::{level} file={path},line={number}::{message}")
        else:
            label = "Ошибка" if level == ERROR else "Предупреждение"
            print(f"{label}: {path}:{number}: {message}")
    if not messages:
        print("Нарушений правил стиля не найдено.")
    elif not errors:
        print("Ошибок правил стиля не найдено.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
