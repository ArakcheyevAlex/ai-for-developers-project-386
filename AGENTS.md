# Календарь звонков

FastAPI запускается из `app/main.py`. Шаблоны Jinja2 с HTMX лежат в
`app/templates/`, тесты pytest — в `tests/`.

- `task install` устанавливает зависимости из `uv.lock`.
- `task dev` запускает приложение на http://127.0.0.1:8000/.
- `task check` последовательно выполняет `task lint` (Ruff), `task typecheck` (mypy) и `task test` (pytest).
- `task fix` применяет автоисправления и форматирование Ruff.

Сообщения коммитов следуют Conventional Commits, например `feat: добавить каталог встреч`.

## Agent skills

### Issue tracker

Задачи и спецификации ведём в GitHub Issues. См. `docs/agents/issue-tracker.md`.

### Triage labels

Используем пять стандартных меток triage. См. `docs/agents/triage-labels.md`.

### Domain docs

У проекта один контекст, общий `GLOSSARY.md` и каталог `docs/adr/`. См. `docs/agents/domain.md`.
