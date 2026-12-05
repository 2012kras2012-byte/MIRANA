# -*- coding: utf-8 -*-
"""
Единый каталог образов MIRANA.

Из catalog.json собирается галерея на сайте; тот же файл заберёт бот
(Telegram сейчас, MAX и VK — позже), чтобы показывать ровно те же образы.

Команды:
    python scripts/catalog.py list                 # что в каталоге
    python scripts/catalog.py build                # пересобрать галерею в index.html
    python scripts/catalog.py add new.jpg --title "Утро в парке" --category mama
    python scripts/catalog.py add *.jpg --title "Зимний свет" --category newyear --new --publish
    python scripts/catalog.py hide <slug>          # убрать с сайта и из бота
    python scripts/catalog.py show <slug>          # вернуть
    python scripts/catalog.py rename <slug> --title "Новое имя"

Флаг --publish в конце публикует изменённые файлы на GitHub через
scripts/github_push.py (если настроен токен).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog.json"
HTML = ROOT / "index.html"

CHIPS_START = "<!-- CATALOG:CHIPS:START -->"
CHIPS_END = "<!-- CATALOG:CHIPS:END -->"
SUB_START = "<!-- CATALOG:SUB:START -->"
SUB_END = "<!-- CATALOG:SUB:END -->"
CATS_START = "<!-- CATALOG:CATS:START -->"
CATS_END = "<!-- CATALOG:CATS:END -->"

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
GALLERY_START = "<!-- CATALOG:GALLERY:START -->"
GALLERY_END = "<!-- CATALOG:GALLERY:END -->"

BOT_URL = "https://t.me/MIRANA_NS_bot"
OUT_W, OUT_H = 900, 1125


def bot_link(item: dict) -> str:
    """Ссылка в бота с конкретным образом: бот откроет этот образ сразу.

    Для образов, которых ещё нет в боте (no_start), ведём просто в бота.
    """
    if item.get("no_start"):
        return BOT_URL
    return f"{BOT_URL}?start=obra_{item['id']}"

TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh",
    "з": "z", "и": "i", "й": "j", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "c",
    "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu",
    "я": "ya",
}


# --------------------------------------------------------------------------- #
# утилиты
# --------------------------------------------------------------------------- #
def load() -> dict:
    if not CATALOG.exists():
        raise SystemExit("Нет catalog.json")
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def save(data: dict) -> None:
    data["updated"] = date.today().isoformat()
    CATALOG.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = "".join(TRANSLIT.get(ch, ch) for ch in text)
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or "obraz"


def count_word(n: int) -> str:
    if n % 10 == 1 and n % 100 != 11:
        return "образ"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return "образа"
    return "образов"


def active_items(data: dict) -> list[dict]:
    items = [i for i in data["items"] if i.get("active", True)]

    def day(item: dict) -> int:
        try:
            return date.fromisoformat(item.get("created", "")).toordinal()
        except ValueError:
            return 0

    # помеченные «новое» — выше; дальше свежая дата, внутри дня порядок добавления
    return sorted(items, key=lambda i: (
        0 if i.get("new") else 1,
        -day(i),
        i.get("order", i["id"]),
        i["id"],
    ))


def category_title(data: dict, cat_id: str) -> str:
    for category in data.get("categories", []):
        if category["id"] == cat_id:
            return category["title"]
    return cat_id


def convert_image(src: Path, dst: Path) -> tuple[int, int, float]:
    """Кроп 4:5 по центру, 900×1125, WebP."""
    with Image.open(src) as im:
        im = im.convert("RGB")
        w, h = im.size
        target = OUT_W / OUT_H
        if w / h > target:
            new_w = int(round(h * target))
            left = (w - new_w) // 2
            im = im.crop((left, 0, left + new_w, h))
        elif w / h < target:
            new_h = int(round(w / target))
            top = (h - new_h) // 2
            im = im.crop((0, top, w, top + new_h))
        im = im.resize((OUT_W, OUT_H), Image.LANCZOS)
        dst.parent.mkdir(parents=True, exist_ok=True)
        im.save(dst, "WEBP", quality=82, method=6)
    return OUT_W, OUT_H, dst.stat().st_size / 1024


# --------------------------------------------------------------------------- #
# сборка галереи
# --------------------------------------------------------------------------- #
def render_chips(data: dict) -> str:
    items = active_items(data)
    used = {i["category"] for i in items}
    total = len(items)
    chips = [
        '        <button class="chip active" data-cat="all" aria-pressed="true">'
        f'<span class="chip-t">Все</span><span class="chip-n">{total}</span></button>'
    ]
    for category in data.get("categories", []):
        if category["id"] not in used:
            continue
        count = sum(1 for i in items if i["category"] == category["id"])
        chips.append(
            f'        <button class="chip" data-cat="{category["id"]}" aria-pressed="false">'
            f'<span class="chip-t">{category["title"]}</span>'
            f'<span class="chip-n">{count}</span></button>'
        )
    return "\n".join(chips)


def render_tiles(data: dict) -> str:
    blocks = []
    for index, item in enumerate(active_items(data), 1):
        desc = item.get("desc", "")
        alt = f'Образ «{item["title"]}» — фотосессия в этом образе'
        badge = '          <span class="tile-new">Новое</span>\n' if item.get("new") else ""
        meta_desc = f'\n            <span class="tile-desc">{desc}</span>' if desc else ""
        name = item["file"].split("/")[-1]
        small = f'img/sm/{name}'
        people = int(item.get("people", 1) or 1)
        people_badge = (
            f'          <span class="tile-people">{people} фото</span>\n'
            if people > 1 else ""
        )
        points = item.get("points") or []
        marks = ""
        if points:
            marks = (
                '          <span class="tile-marks" aria-hidden="true">'
                + "".join(
                    f'<span class="tile-mark" style="left:{x}%;top:{y}%">{i + 1}</span>'
                    for i, (x, y) in enumerate(points)
                )
                + "</span>\n"
            )
        blocks.append(
            f'        <a class="tile" href="{bot_link(item)}" data-cat="{item["category"]}" data-people="{people}">\n'
            f'          <img src="{item["file"]}" srcset="{small} 450w, {item["file"]} 900w"\n'
            f'               sizes="(max-width: 760px) 46vw, (max-width: 1180px) 31vw, 23vw"\n'
            f'               alt="{alt}" loading="lazy" decoding="async" '
            f'width="{OUT_W}" height="{OUT_H}">\n'
            f'{badge}'
            f'{people_badge}'
            f'{marks}'
            f'          <span class="tile-idx">{index:02d}</span>\n'
            f'          <span class="tile-meta">\n'
            f'            <span class="tile-title">{item["title"]}</span>{meta_desc}\n'
            f'          </span>\n'
            f'          <span class="tile-cta">Выбрать образ <span aria-hidden="true">→</span></span>\n'
            f'        </a>'
        )
    return "\n\n".join(blocks)


def render_cats(data: dict) -> str:
    items = active_items(data)
    cells = []
    used = 0
    for index, category in enumerate(data.get("categories", [])):
        count = sum(1 for i in items if i["category"] == category["id"])
        if not count:
            continue
        number = ROMAN[used] if used < len(ROMAN) else str(used + 1)
        used += 1
        desc = category.get("desc", "")
        tail = f" · {desc}" if desc else ""
        cells.append(
            f'        <button class="card-cell" type="button" data-filter="{category["id"]}">\n'
            f'          <span class="n">{number}</span>\n'
            f'          <h3>{category["title"]}</h3>\n'
            f'          <p>{count} {count_word(count)}{tail}</p>\n'
            f'        </button>'
        )
    if not cells:
        return '<div class="cards-2" data-count="0"></div>'
    layout = "1fr" if used == 1 else "1fr 1fr"
    return (
        f'      <div class="cards-2 reveal" data-count="{used}" '
        f'style="margin-top:34px;grid-template-columns:{layout}">\n'
        + "\n".join(cells)
        + "\n      </div>"
    )


def render_sub(data: dict) -> str:
    items = active_items(data)
    cats = []
    for category in data.get("categories", []):
        if any(i["category"] == category["id"] for i in items):
            cats.append(category["title"].lower())
    tail = f": {', '.join(cats)}." if cats else "."
    return (f'В каталоге <span data-catalog-count>{len(items)} {count_word(len(items))}</span>{tail} '
            f'Коллекция пополняется каждую неделю — новые образы приходят и в бота.')


def build(data: dict | None = None) -> int:
    data = data or load()
    html = HTML.read_text(encoding="utf-8")
    items = active_items(data)

    missing = [i["file"] for i in items if not (ROOT / i["file"]).exists()]
    if missing:
        print("× Нет файлов картинок: " + ", ".join(missing))
        return 1

    for start, end, body in (
        (CHIPS_START, CHIPS_END, "\n" + render_chips(data) + "\n        "),
        (GALLERY_START, GALLERY_END, "\n        " + render_tiles(data) + "\n\n        "),
        (SUB_START, SUB_END, render_sub(data)),
        (CATS_START, CATS_END, "\n" + render_cats(data) + "\n      "),
    ):
        if start not in html or end not in html:
            # блок могли убрать из вёрстки — это не ошибка
            continue
        head, rest = html.split(start, 1)
        _, tail = rest.split(end, 1)
        html = f"{head}{start}{body}{end}{tail}"

    html = re.sub(
        r"<span data-catalog-count>[^<]*</span>",
        f'<span data-catalog-count>{len(items)} {count_word(len(items))}</span>',
        html,
    )

    HTML.write_text(html, encoding="utf-8")
    print(f"✓ Галерея собрана: {len(items)} {count_word(len(items))}")
    print(f"  категорий с образами: {len({i['category'] for i in items})}")
    return 0


# --------------------------------------------------------------------------- #
# команды
# --------------------------------------------------------------------------- #
def cmd_list(data: dict) -> int:
    items = data["items"]
    print(f"\n{'id':>3}  {'slug':<22} {'кат.':<10} {'актив':<6} new  название")
    print("-" * 88)
    for item in sorted(items, key=lambda i: i["id"]):
        state = "да" if item.get("active", True) else "скрыт"
        new = "★" if item.get("new") else " "
        print(f"{item['id']:>3}  {item['slug']:<22} {item['category']:<10} {state:<6} {new}    {item['title']}")
    live = len(active_items(data))
    print(f"\nВсего записей: {len(items)} · на сайте и в боте: {live}")
    return 0


def cmd_add(data: dict, files: list[str], title: str | None, category: str,
            slug: str | None, desc: str, is_new: bool) -> int:
    cats = {c["id"] for c in data.get("categories", [])}
    if category not in cats:
        print(f"× Нет категории «{category}». Доступны: {', '.join(sorted(cats))}")
        return 2

    paths = [Path(f) for f in files]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        print("× Не найдены файлы: " + ", ".join(missing))
        return 2
    if len(paths) > 1 and title:
        print("· Файлов несколько — к названию добавится номер: «{title} 2», «{title} 3»…")

    next_id = max((i["id"] for i in data["items"]), default=0) + 1
    added = []

    for index, src in enumerate(paths):
        item_title = title or src.stem
        if len(paths) > 1 and index > 0 and title:
            item_title = f"{title} {index + 1}"
        item_slug = slug or slugify(item_title)
        if len(paths) > 1:
            item_slug = f"{slugify(title or src.stem)}-{index + 1}" if title else slugify(src.stem)
        if any(i["slug"] == item_slug for i in data["items"]):
            item_slug = f"{item_slug}-{next_id}"

        dst = ROOT / "img" / f"{item_slug}.webp"
        w, h, kb = convert_image(src, dst)
        data["items"].append({
            "id": next_id,
            "slug": item_slug,
            "title": item_title,
            "desc": desc,
            "category": category,
            "file": f"img/{item_slug}.webp",
            "new": bool(is_new),
            "active": True,
            "uses": 0,
            "created": date.today().isoformat(),
        })
        added.append((item_slug, item_title, kb))
        next_id += 1
        print(f"  + {item_slug:<24} {w}×{h}  {kb:.0f} КБ")

    save(data)
    build(data)
    print(f"\n✓ Добавлено {len(added)}. Не забудьте --publish или опубликуйте вручную.")
    return 0


def find_item(data: dict, slug: str) -> dict | None:
    for item in data["items"]:
        if item["slug"] == slug:
            return item
    return None


def cmd_toggle(data: dict, slug: str, active: bool) -> int:
    item = find_item(data, slug)
    if not item:
        print(f"× Нет образа {slug}")
        return 2
    item["active"] = active
    save(data)
    build(data)
    print(("✓ Возвращён: " if active else "✓ Убран: ") + slug)
    return 0


def cmd_rename(data: dict, slug: str, title: str | None, desc: str | None) -> int:
    item = find_item(data, slug)
    if not item:
        print(f"× Нет образа {slug}")
        return 2
    if title:
        item["title"] = title
    if desc is not None:
        item["desc"] = desc
    save(data)
    build(data)
    print(f"✓ Обновлён: {slug}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Каталог образов MIRANA")
    parser.add_argument("command", choices=["list", "build", "add", "hide", "show", "rename"])
    parser.add_argument("target", nargs="*", help="файлы для add или slug для hide/show/rename")
    parser.add_argument("--title")
    parser.add_argument("--desc", default="")
    parser.add_argument("--category", default="semya")
    parser.add_argument("--slug")
    parser.add_argument("--new", action="store_true")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()

    data = load()

    if args.command == "list":
        return cmd_list(data)
    if args.command == "build":
        code = build(data)
    elif args.command == "add":
        if not args.target:
            print("Укажите файлы: python scripts/catalog.py add new.jpg --title \"…\" --category mama")
            return 2
        code = cmd_add(data, args.target, args.title, args.category, args.slug, args.desc, args.new)
    elif args.command == "hide":
        code = cmd_toggle(data, args.target[0], False) if args.target else 2
    elif args.command == "show":
        code = cmd_toggle(data, args.target[0], True) if args.target else 2
    else:
        code = cmd_rename(data, args.target[0], args.title, args.desc) if args.target else 2

    if code == 0 and args.publish:
        print("\nПубликация…")
        subprocess.run([sys.executable, str(ROOT / "scripts" / "github_push.py"),
                        "каталог: обновление образов"], check=False)
    return code


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(main())
