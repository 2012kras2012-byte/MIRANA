# -*- coding: utf-8 -*-
"""
Перенос шаблонов бота на сайт.

Читает список шаблонов из face-swap-bot/main.py (TEMPLATE_CATALOG), скачивает
картинки из публичного репозитория, конвертирует в WebP 4:5 и дописывает
записи в catalog.json. Старые записи сайта помечаются active=false.

    python scripts/import_bot_templates.py --dry-run   # показать план
    python scripts/import_bot_templates.py             # скачать и добавить
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog.json"
MAIN_PY = ROOT.parent / "face-swap-bot" / "main.py"
SRC_DIR = ROOT / "img" / "_src"

OWNER, REPO = "2012kras2012-byte", "face-swap-test"
RAW = f"https://raw.githubusercontent.com/{OWNER}/{REPO}/main/"
OUT_W, OUT_H = 900, 1125

TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh",
    "з": "z", "и": "i", "й": "j", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "c",
    "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu",
    "я": "ya",
}

CATEGORY_TITLES = {
    "newyear": "Зимний свет",
    "family": "Семейный портрет",
    "march8": "Весенний свет",
    "feb23": "Мужской портрет",
    "birthday": "Праздник",
    "halloween": "Мистика",
    "portrait": "Портрет",
}

ROW_RE = re.compile(
    r'\{"id":\s*(\d+),\s*"file":\s*"([^"]+)",\s*"title":\s*"([^"]+)",\s*"category":\s*"([^"]+)"'
    r'(?:,\s*"new":\s*True)?\}'
)


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = "".join(TRANSLIT.get(ch, ch) for ch in text)
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    if not text:
        return "obraz"
    if text.isdigit():
        return f"obraz-{text}"
    return text


def parse_bot_catalog() -> list[dict]:
    if not MAIN_PY.exists():
        raise SystemExit(f"Нет {MAIN_PY}")
    source = MAIN_PY.read_text(encoding="utf-8")
    start = source.find("TEMPLATE_CATALOG = [")
    end = source.find("]", start)
    block = source[start:end]
    items = []
    for m in ROW_RE.finditer(block):
        items.append({
            "id": int(m.group(1)),
            "file": m.group(2),
            "title": m.group(3),
            "category": m.group(4),
        })
    return items


def download(filename: str) -> Path:
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    dst = SRC_DIR / filename
    if dst.exists() and dst.stat().st_size > 1024:
        return dst
    req = urllib.request.Request(RAW + urllib.parse.quote(filename), headers={"User-Agent": "mirana"})
    with urllib.request.urlopen(req, timeout=90) as resp:
        dst.write_bytes(resp.read())
    return dst


def convert(src: Path, dst: Path, anchor: str = "top") -> tuple[int, int, float, tuple[int, int]]:
    with Image.open(src) as im:
        im = im.convert("RGB")
        orig = im.size
        w, h = im.size
        target = OUT_W / OUT_H
        if w / h > target:                       # шире 4:5 — режем бока
            new_w = int(round(h * target))
            left = (w - new_w) // 2
            im = im.crop((left, 0, left + new_w, h))
        elif w / h < target:                     # выше 4:5 — сдвигаем к верху
            new_h = int(round(w / target))
            top = 0 if anchor == "top" else (h - new_h) // 2
            im = im.crop((0, top, w, top + new_h))
        im = im.resize((OUT_W, OUT_H), Image.LANCZOS)
        dst.parent.mkdir(parents=True, exist_ok=True)
        im.save(dst, "WEBP", quality=82, method=6)
    return OUT_W, OUT_H, dst.stat().st_size / 1024, orig


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--keep-old", action="store_true", help="не скрывать прежние образы")
    parser.add_argument("--anchor", default="top", choices=["top", "center"])
    args = parser.parse_args()

    bot_items = parse_bot_catalog()
    print(f"Шаблонов в боте: {len(bot_items)}")
    data = json.loads(CATALOG.read_text(encoding="utf-8"))

    existing = {i["slug"] for i in data["items"]}
    used_ids = {i["id"] for i in data["items"]}
    next_id = max(used_ids, default=0) + 1

    if not args.keep_old:
        for item in data["items"]:
            item["active"] = False

    added = []
    for n, bot_item in enumerate(bot_items, 1):
        slug = slugify(bot_item["title"])
        if slug in existing:
            slug = f"{slug}-{bot_item['id']}"
        print(f"[{n:2}/{len(bot_items)}] {bot_item['file']:<32} → {slug}", end="", flush=True)
        if args.dry_run:
            print("  (план)")
            continue
        try:
            src = download(bot_item["file"])
            w, h, kb, orig = convert(src, ROOT / "img" / f"{slug}.webp", args.anchor)
            print(f"  {orig[0]}×{orig[1]} → {w}×{h}, {kb:.0f} КБ")
        except (urllib.error.URLError, OSError, ValueError) as exc:
            print(f"  ОШИБКА: {exc}")
            continue

        data["items"].append({
            "id": next_id,
            "slug": slug,
            "title": bot_item["title"],
            "desc": "",
            "category": bot_item["category"],
            "file": f"img/{slug}.webp",
            "new": True,
            "active": True,
            "uses": 0,
            "created": date.today().isoformat(),
        })
        existing.add(slug)
        added.append(slug)
        next_id += 1

    if args.dry_run:
        print("\n--dry-run: каталог не менялся.")
        return 0

    for category_id, title in CATEGORY_TITLES.items():
        if any(i["category"] == category_id for i in data["items"]):
            if not any(c["id"] == category_id for c in data.get("categories", [])):
                data.setdefault("categories", []).append({"id": category_id, "title": title})

    data["updated"] = date.today().isoformat()
    CATALOG.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n✓ Добавлено {len(added)} образов, всего записей: {len(data['items'])}")
    print("Дальше: python scripts/catalog.py build")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(main())
