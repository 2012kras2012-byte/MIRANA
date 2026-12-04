# Единый каталог образов: сайт + бот

Задача: образы живут в одном месте. Добавили фотосессию — она появилась и на сайте,
и в галерее бота. Убрали невостребованную — исчезла везде. Потом то же самое
подхватят боты для MAX и VK.

## Как устроено

```
                    catalog.json  +  img/*.webp
                    (репозиторий 2012kras2012-byte/MIRANA)
                              │
              ┌───────────────┴────────────────┐
              │                                │
   GitHub Pages: сайт                Amvera: бот (main.py)
   сборка галереи из JSON            читает JSON при старте
   скриптом catalog.py               и по команде /api/reload
              │                                │
              └────────► одни и те же образы ◄─┘
                              │
                     MAX-бот, VK-бот (позже)
                     — тот же JSON и те же картинки
```

Ключевая мысль: **каталог — это данные, а не код**. Сейчас у бота 26 шаблонов
зашиты списком в `main.py`, у сайта 15 образов зашиты в `index.html`. Оба списка
расходятся уже сегодня. Дальше правим только `catalog.json`.

## Формат `catalog.json`

```json
{
  "updated": "2026-12-04",
  "categories": [
    { "id": "semya", "title": "Вся семья" },
    { "id": "mama",  "title": "Мама и ребёнок" }
  ],
  "items": [
    {
      "id": 1,                          // стабильный номер, на него ссылается бот
      "slug": "len-i-shtory",           // имя файла без расширения
      "title": "Лён и белые шторы",     // подпись в галерее
      "desc": "Двое · мягкий утренний свет",
      "category": "mama",
      "file": "img/len-i-shtory.webp",  // путь в репозитории
      "new": false,                     // плашка «Новое»
      "active": true,                   // false = скрыт на сайте и в боте
      "uses": 0,                        // сколько раз заказывали (пишет бот)
      "created": "2026-12-04"
    }
  ]
}
```

Правила:

- **`id` не переиспользуем** — на него ссылаются заказы в базе бота.
- **Скрываем через `active: false`**, а не удалением: история заказов и статистика
  остаются, вернуть образ — один флаг.
- `file` — путь **от корня репозитория** `MIRANA`. Картинки 4:5, WebP, 900×1125.

## Что уже работает (сайт)

`scripts/catalog.py` — единственный инструмент, которым правится каталог.

```powershell
# что в каталоге
python scripts/catalog.py list

# пересобрать галерею в index.html из catalog.json (без публикации)
python scripts/catalog.py build

# добавить новые образы: кроп 4:5, WebP, запись в каталог, пересборка галереи, публикация
python scripts/catalog.py add D:\фото\utro.jpg --title "Утро в парке" --category mama --new --publish

# добавить сразу пачкой
python scripts/catalog.py add D:\фото\*.jpg --title "Зимний свет" --category newyear --new --publish

# убрать из сайта и бота (не удаляя запись)
python scripts/catalog.py hide zimnij

# вернуть обратно
python scripts/catalog.py show zimnij

# переименовать / поменять подпись
python scripts/catalog.py rename utro --title "Утро в спальне" --desc "Один · свет из окна"
```

В `index.html` галерея и фильтры лежат между маркерами
`<!-- CATALOG:GALLERY:START --> … <!-- CATALOG:GALLERY:END -->` и
`<!-- CATALOG:CHIPS:START --> … <!-- CATALOG:CHIPS:END -->`. Скрипт переписывает
только то, что между ними, остальную вёрстку не трогает.

Счётчик в подзаголовке («В каталоге 15 образов…») тоже обновляется автоматически.

## Переход с сайта в бота (deep link)

Сайт — витрина: **на нём ничего не покупается**. Человек смотрит образы, нажимает
на понравившийся и попадает в бота уже с этим образом.

Каждая карточка ведёт не просто в бота, а в конкретный образ:

```
https://t.me/MIRANA_NS_bot?start=obra_12
```

`obra_12` — это `id` из `catalog.json`. Ссылку подставляет `scripts/catalog.py`
при сборке галереи, руками ничего писать не нужно.

Чтобы бот открывал выбранный образ, в `main.py` нужен разбор payload:

```python
from aiogram.filters import CommandStart, CommandObject

@dp.message(CommandStart(deep_link=True))
async def start_with_payload(message: types.Message, command: CommandObject):
    payload = (command.args or "").strip()
    template_id = None
    if payload.startswith("obra_"):
        try:
            template_id = int(payload[5:])
        except ValueError:
            template_id = None
    if template_id and template_id in TEMPLATE_FILES:
        # открыть галерею/экран образа с этим шаблоном
        await open_gallery(message, preselect=template_id)
    else:
        await open_gallery(message)
```

Пока патч не выкачен, `?start=obra_12` работает как обычный вход в бота —
Telegram передаст параметр, бот его просто проигнорирует. Ничего не ломается.

Тот же формат payload (`obra_<id>`) годится для MAX и VK: у них свои схемы
ссылок, а значение параметра остаётся прежним — каталог от платформы не зависит.

## Что нужно сделать в боте (патч `main.py`)

Сейчас бот берёт шаблоны из списка `TEMPLATE_CATALOG` и качает картинки из
репозитория `face-swap-test`. Нужно научить его читать `catalog.json`.

### 1. Загрузка каталога

```python
CATALOG_URL = os.getenv(
    "CATALOG_URL",
    "https://raw.githubusercontent.com/2012kras2012-byte/MIRANA/main/catalog.json",
)

def _parse_catalog(raw: bytes) -> Optional[dict]:
    data = json.loads(raw.decode("utf-8"))
    items = []
    for item in data.get("items", []):
        if not item.get("active", True):
            continue
        items.append({
            "id": int(item["id"]),
            "file": item["file"],          # путь в репозитории MIRANA
            "title": item["title"],
            "category": item.get("category", "other"),
            "new": bool(item.get("new")),
        })
    if not items:
        return None
    return {"items": items, "categories": data.get("categories", [])}


def reload_catalog() -> bool:
    """Подтягивает catalog.json. При ошибке остаётся прежний каталог."""
    global TEMPLATE_CATALOG, TEMPLATE_FILES, TEMPLATE_META, TEMPLATE_CATEGORIES
    try:
        parsed = _parse_catalog(_download_with_retry(CATALOG_URL, attempts=2))
        if not parsed:
            return False
        TEMPLATE_CATALOG = parsed["items"]
        TEMPLATE_FILES = {t["id"]: t["file"] for t in TEMPLATE_CATALOG}
        TEMPLATE_META = {t["id"]: t for t in TEMPLATE_CATALOG}
        if parsed["categories"]:
            TEMPLATE_CATEGORIES = parsed["categories"]
        logger.info("Каталог обновлён: %s образов", len(TEMPLATE_CATALOG))
        return True
    except Exception as exc:
        logger.warning("Каталог не обновился, работаем на прежнем: %s", exc)
        return False
```

Вызвать `reload_catalog()` один раз при старте (в `main()` рядом с
`warm_templates()`), а встроенный `TEMPLATE_CATALOG` оставить как запасной —
если GitHub недоступен при старте, бот поднимется на вшитом списке.

### 2. Картинки из нового репозитория

`_template_urls()` уже собирает адреса из `REPO_OWNER` / `REPO_NAME`, поэтому
достаточно переменных окружения на Amvera:

```
TEMPLATES_REPO_OWNER=2012kras2012-byte
TEMPLATES_REPO_NAME=MIRANA
```

### 3. Кэш не должен «залипать»

Сейчас кэш называется `{id}.jpg`. Если картинку под тем же id заменили,
бот продолжит отдавать старую. Правится одной строкой — добавить в имя
хэш пути:

```python
cache_path = os.path.join(TEMPLATES_DIR, f"{tid}-{hashlib.md5(filename.encode()).hexdigest()[:8]}.jpg")
```

### 4. Обновление без рестарта

```python
RELOAD_TOKEN = os.getenv("RELOAD_TOKEN", "")

async def handle_reload(request: web.Request) -> web.Response:
    if RELOAD_TOKEN and request.headers.get("X-Reload-Token") != RELOAD_TOKEN:
        return web.json_response({"ok": False, "error": "forbidden"}, status=403)
    ok = await asyncio.to_thread(reload_catalog)
    return web.json_response({"ok": ok, "templates": len(TEMPLATE_FILES)})

app.router.add_get("/api/reload", handle_reload)
```

После публикации новых образов дёргаем:

```powershell
curl.exe -H "X-Reload-Token: <секрет>" https://mirana-ns-iv2026.waw0.amvera.tech/api/reload
```

Бот перечитает каталог, не перезапускаясь. Без токена эндпоинт работает только
изнутри — задайте `RELOAD_TOKEN` в переменных Amvera.

### 5. Категории

`TEMPLATE_CATEGORIES` заменяется на список из каталога, поэтому новые категории
(«Парная», «Детская») не требуют правки кода — только записи в `catalog.json`.

## Порядок миграции (без риска для боевого бота)

1. **Перенести 26 нынешних шаблонов** из `face-swap-test` в `MIRANA/img/`
   (или оставить файлы на месте и прописать их в `catalog.json` как есть).
2. Прогнать `catalog.py build` и `check_images.py` — сайт собирается.
3. На **тестовом** стенде (`face-iv2026`) выкатить патч, проверить:
   `/api/templates` отдаёт 26 образов, галерея в Mini App работает, заказ
   проходит, картинка шаблона приходит.
4. Только после этого — боевой `mirana-ns`.
5. Сайт и бот показывают одно и то же; дальше каждая новая фотосессия —
   одна команда `catalog.py add … --publish`.

## Недельный цикл (когда всё готово)

```powershell
# 1. положили новые фото в папку, например D:\foto\2026-12-11\
python scripts/catalog.py add D:\foto\2026-12-11\*.jpg `
  --title "Новогодняя ночь" --category newyear --new --publish

# 2. заставили бота перечитать каталог
curl.exe -H "X-Reload-Token: <секрет>" https://mirana-ns-iv2026.waw0.amvera.tech/api/reload

# 3. убрать невостребованные
python scripts/catalog.py hide <slug> --publish
curl.exe -H "X-Reload-Token: <секрет>" https://mirana-ns-iv2026.waw0.amvera.tech/api/reload
```

Пятнадцать минут в неделю: отобрать кадры, дать названия, запустить две команды.

## MAX и VK

Оба бота используют тот же `catalog.json` и те же картинки. Различается только
платёжный слой платформы. Поэтому в каталоге нет ничего платформенного: id,
название, категория, картинка. Это и есть точка, из которой потом растут
`platform.js` и адаптеры из `PROMPT-WEB-MULTIPLATFORM.md`.

## Что важно не сломать

- `id` в базе заказов — не переиспользовать и не перенумеровывать.
- Пока бот на старом коде, `catalog.json` — только для сайта. Бот начнёт его
  читать после патча и деплоя.
- Публичный репозиторий: в каталоге не должно быть ничего секретного
  (внутренних пометок, цен закупки, имён клиентов).
