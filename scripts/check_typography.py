#!/usr/bin/env python3
"""Проверяет тире, дефисы и кавычки в Markdown-файлах по правилам ОП-02 и ОП-03.

Не проверяются: блоки кода, текст в обратных кавычках и в «ёлочках»,
строки с примерами «Неверно», строки примечаний (`!!!`). Код выхода 1,
если найдены нарушения.
"""
import re
import sys
from pathlib import Path

CHECKS = [
    (re.compile(r"—"), "длинное тире «—»: используйте среднее «–» (ОП-02)"),
    (re.compile(r"(?<=\S) - (?=\S)"), "дефис с пробелами: в предложении нужно тире «–» (ОП-02)"),
    (re.compile(r"(?<![\d.])\d+\s+[-–]\s+\d+(?![\d.])"), "диапазон чисел с пробелами: пишите «10–15» (ОП-02)"),
    (re.compile(r"\""), "прямые кавычки: используйте «ёлочки» (ОП-03)"),
]
SKIPPED = re.compile(r"`[^`]*`|«[^»]*»|„[^“]*“|\]\([^)]*\)")
LIST_MARKER = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+(?:\[[ x]\]\s+)?")


def check(path: Path) -> list[str]:
    problems = []
    in_code = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            in_code = not in_code
            continue
        if in_code or stripped.startswith(("**Неверно", "!!!")):
            continue
        text = SKIPPED.sub("", LIST_MARKER.sub("", line))
        for pattern, message in CHECKS:
            if pattern.search(text):
                problems.append(f"{path}:{number}: {message}")
    return problems


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "docs")
    problems = []
    for path in sorted(root.rglob("*.md")):
        problems.extend(check(path))
    print("\n".join(problems) if problems else "Нарушений типографики не найдено.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
