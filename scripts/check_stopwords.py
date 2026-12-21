#!/usr/bin/env python3
"""Проверяет Markdown-файлы на стоп-слова из руководства по стилю.

Не проверяются: файл глоссария, блоки кода, текст в кавычках «» и в обратных
кавычках, строки с примерами «Неверно». Код выхода 1, если найдены нарушения.
"""
import re
import sys
from pathlib import Path

STOPWORDS = [
    r"необходимо", r"требуется", r"соответствующ\w*", r"осуществл\w*",
    r"производ(ит|ят|ится|ятся)\w*", r"функционал(?!ьн)\w*", r"данн(ый|ая|ое|ого|ой|ом|ую)",
    r"в целях", r"явля\w*", r"просто", r"легко", r"всего лишь",
    r"кликн\w*", r"юзер\w*", r"пофикс\w*", r"зааппрув\w*", r"смёрж\w*",
]
PATTERN = re.compile(r"(?<![\w-])(" + "|".join(STOPWORDS) + r")(?![\w-])", re.IGNORECASE)
SKIP_FILES = {"glossary.md"}
QUOTED = re.compile(r"«[^»]*»|`[^`]*`|„[^“]*“")


def check(path: Path) -> list[str]:
    problems = []
    in_code = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
            continue
        if in_code or line.lstrip().startswith("**Неверно"):
            continue
        for match in PATTERN.finditer(QUOTED.sub("", line)):
            problems.append(f"{path}:{number}: стоп-слово «{match.group(0)}»")
    return problems


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "docs")
    problems = []
    for path in sorted(root.rglob("*.md")):
        if path.name not in SKIP_FILES:
            problems.extend(check(path))
    print("\n".join(problems) if problems else "Стоп-слова не найдены.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
