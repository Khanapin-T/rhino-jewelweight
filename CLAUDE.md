# JewelWeight — плагин Rhino 8 для расчёта веса ювелирных изделий

Полная постановка: [docs/SPEC.md](docs/SPEC.md). Текущий статус: [PROGRESS.md](PROGRESS.md).

## Стек
- Rhino 8 (Windows), Python 3 (CPython 3.9 из ScriptEditor), UI на Eto.Forms.
- Только RhinoCommon, rhinoscriptsyntax, Eto.Forms и стандартная библиотека Python. Без pip.
- .rhp/.yak собирает пользователь сам (ScriptEditor → Create Project / Publish). Установка только через .yak.

## Структура
- `src/commands/JewelWeight.py` — скрипт-команда: проверка версии Rhino, открытие окна.
- `src/lib/jewelweight/` — библиотека (пакет с `__init__.py`).
  - Чистый Python, без Rhino: `compat` (версия), `metals` (стандартные плотности), `calc` (проверки, единицы, вес, тексты), `history` (лента, старые сверху), `settings` (переопределения плотностей, свои сплавы), `storage` (JSON в %APPDATA%\JewelWeight, schema_version, миграции, бэкап), `theme` (цвета тёмной темы).
  - С Rhino: `rhino_adapter` (выбор, геометрия → `calc.ObjectCheck`, очистка копии STL), `ui` (окно Eto).
- В конце docs/SPEC.md есть раздел «Изменения» — он важнее исходного текста.
- `src/icons/` — SVG-иконки (light/dark) для проекта и команды; `src/shared/README.txt` — README для .yak (UTF-8 с BOM).
- `installer/` — `install.py`, `uninstall.py`, `README.txt` (для пользователя). `tools/make_package.py` собирает `dist/JewelWeight-Setup-<version>.py` (основной способ: один файл, все файлы зашиты в `_PAYLOAD`, перетащить во viewport Rhino 8.10+) и `dist/JewelWeight-<version>.zip`. Установщик кладёт программу в `%APPDATA%\JewelWeight\app`, создаёт псевдоним `JewelWeight` → `_-ScriptEditor _Run` и открывает панель `%APPDATA%\JewelWeight\JewelWeight.rui` (её генерирует `tools/make_rui.py` из `src/icons/toolbar/*.png`, ID фиксированные). Релиз: `gh release create v<версия> dist/...`.
- `JewelWeight.rhproj` (корень) — проект ScriptEditor на будущее для .yak: хранит ID плагина, коммитить, не пересоздавать. Сборке .yak нужен Rhino с интернетом; на ПК пользователя его нет. Подробнее — [docs/BUILD.md](docs/BUILD.md).
- `__version__` в `src/lib/jewelweight/__init__.py` = Version проекта ScriptEditor.
- `tests/` — unittest для чистых модулей: `python -X utf8 -m unittest discover -s tests -v`.

## Правила
- Rhino я запустить не могу: пишу код, пользователь запускает его в ScriptEditor и присылает ошибки. Никогда не утверждать, что код проверен в Rhino.
- Если не уверен в методе API, сверяться с developer.rhino3d.com; методы не выдумывать.
- Логика отдельно от UI. В чистых модулях нельзя импортировать Rhino, Eto и scriptcontext.
- Код совместим с Python 3.9: без `match` и без `X | None`.
- Комментарии в коде на английском. Интерфейс полностью на русском (кнопка выбора — «ВЫБРАТЬ ОБЪЕКТЫ»).
- Настройки и история в UTF-8; в настройках `schema_version` с миграцией; битый или неизвестный файл → бэкап и сброс к стандартным.
- Работаем по фазам (см. SPEC). После каждой фазы остановиться и ждать «работает» или ошибку.
- Коммит только после «работает». Без Co-Authored-By и любых упоминаний AI.
- Субагентов не используем: проект маленький, всё делаю сам (inline).

## Pythonnet / Eto: заметки
- `TableCell`/`TableRow` создавать явно (неявные преобразования Control → TableCell из Python не работают).
- Методы с out-параметрами возвращают кортеж: `mesh.IsManifold(True)` → `(ok, oriented, boundary)`.
- Модули кешируются на весь сеанс Rhino; команда вызывает `jewelweight.reload_modules()` перед открытием нового окна.
- Открытое окно хранится в `scriptcontext.sticky["JewelWeight.window"]`.
- Кнопки рисуются на `Drawable` (`ui._ColorButton`): у нативных WPF-кнопок при наведении свой цвет. Клик выполняется через `Application.Instance.AsyncInvoke`, после отпускания мыши, иначе захват мыши ломает выбор во viewport.
- Значение enum с именем `None` из Python недоступно (даже через `getattr`): брать через `System.Enum.Parse(clr.GetClrType(EnumType), "None")` — `ui._enum_member`.
