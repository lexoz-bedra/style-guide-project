# style-guide-project

Руководство по стилю для разработки и оформления проектной документации (лабораторная работа 3 по дисциплине «Проектная документация», Университет ИТМО). Документация ведётся по методологии Docs as Code: Markdown в репозитории, сборка MkDocs, автоматический линтинг и публикация на GitHub Pages.

Опубликованная версия: <https://lexoz-bedra.github.io/style-guide-project/>

## Быстрый старт

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
mkdocs serve
```

После запуска сайт доступен по адресу <http://127.0.0.1:8000>.

## Структура репозитория

| Путь | Назначение |
| --- | --- |
| `docs/` | исходные тексты руководства в Markdown |
| `scripts/check_stopwords.py` | проверка стоп-слов |
| `scripts/check_typography.py` | проверка тире, дефисов и кавычек |
| `scripts/check_style.py` | проверка правил стиля: ё, даты, числа, единицы, обращение «вы», термины, структура файла, длина предложений и заголовков |
| `scripts/terms.txt` | список терминов и написания названий для `check_style.py` |
| `mkdocs.yml` | настройки сайта и навигация |
| `.markdownlint.yaml` | правила линтинга Markdown |
| `.github/workflows/` | автоматические проверки и публикация |
| `CONTRIBUTING.md` | как вносить изменения |

## Как внести вклад

Прочитайте [CONTRIBUTING.md](CONTRIBUTING.md). Изменения вносятся через ветки и pull request.
