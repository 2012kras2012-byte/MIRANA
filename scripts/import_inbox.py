# -*- coding: utf-8 -*-
"""Разовая загрузка фото из inbox в каталог: категории + названия."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "inbox"
CATALOG = ROOT / "catalog.json"
OUT_W, OUT_H = 900, 1125
QUALITY = 78

TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh",
    "з": "z", "и": "i", "й": "j", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "c",
    "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu",
    "я": "ya",
}

CATEGORIES = [
    {"id": "deti", "title": "Дети", "desc": "Малыши и школьники с Дедом Морозом, ёлкой и подарками."},
    {"id": "novyj-god", "title": "Новый год", "desc": "Кадры с животными: коза, ягнёнок, лошадь."},
    {"id": "elka", "title": "Ёлка", "desc": "Взрослые образы: ёлка, банты, Гринч, бенгальские огни."},
]

# файл → (категория, название)
ITEMS = {
    # ── дети ──
    "IMG_0581": ("deti", "Смех с Дедом Морозом"),
    "IMG_0583": ("deti", "У ёлки с бантом"),
    "IMG_0584": ("deti", "Какао у камина"),
    "IMG_0592": ("deti", "Юный волшебник"),
    "IMG_0593": ("deti", "Сова и свечи"),
    "IMG_0594": ("deti", "Учитель и ученик"),
    "IMG_0595": ("deti", "Девочка и Дед Мороз"),
    "IMG_0596": ("deti", "Северный олень"),
    "IMG_0597": ("deti", "Красная шапка"),
    "IMG_0598": ("deti", "Малыш с Дедом Морозом"),
    "IMG_0601": ("deti", "Письмо Деду Морозу"),
    "IMG_0602": ("deti", "Под ёлкой с Дедом"),
    "IMG_0603": ("deti", "Щелкунчик и мальчик"),
    "IMG_0604": ("deti", "Щелкунчик и девочка"),
    "IMG_0605": ("deti", "Девочка с ягнёнком"),
    "IMG_0606": ("deti", "Год 2027"),
    "IMG_0607": ("deti", "Коза и девочка"),
    "IMG_0608": ("deti", "Лошадь и сани"),

    # ── новый год (животные) ──
    "IMG_0587": ("novyj-god", "Лошадь и Гринч"),
    "IMG_0589": ("novyj-god", "Коза и красное платье"),
    "IMG_0591": ("novyj-god", "Олень над головой"),
    "IMG_0609": ("novyj-god", "Кокошник и коза"),
    "IMG_0610": ("novyj-god", "Ягнёнок в дверях"),

    # ── ёлка ──
    "IMG_0579": ("elka", "Ёлка в городе"),
    "IMG_0580": ("elka", "Платье-ёлка"),
    "IMG_0585": ("elka", "Гринч и подарки"),
    "IMG_0586": ("elka", "Отражение в шаре"),
    "IMG_0588": ("elka", "Объятия с Гринчем"),
    "IMG_0599": ("elka", "Гринч и бокал"),
    "IMG_0600": ("elka", "Трон Деда Мороза"),
    "IMG_0611": ("elka", "Пряничное платье"),
    "IMG_0612": ("elka", "Снег и жёлтое"),
    "IMG_0613": ("elka", "Красное платье у камина"),
    "IMG_0614": ("elka", "На ёлке в золоте"),
    "IMG_0615": ("elka", "Балерина и снеговик"),
    "IMG_0616": ("elka", "Красная шапка и кукла"),
    "IMG_0617": ("elka", "Кокошник у ёлки"),
    "IMG_0618": ("elka", "Гринч и бенгальские огни"),
    "IMG_0619": ("elka", "Сюрприз с Дедом"),
    "IMG_0620": ("elka", "Поцелуй с Дедом Морозом"),
    "IMG_0621": ("elka", "Бант-подарок"),
    "IMG_0622": ("elka", "Бант и гирлянды"),
    "IMG_0623": ("elka", "Дед Мороз и спутница"),
    "IMG_0624": ("elka", "Гринч и поцелуй"),
}


def slugify(text: str) -> str:
    text = "".join(TRANSLIT.get(ch, ch) for ch in text.lower())
    out = "".join(ch if ch.isalnum() else "-" for ch in text)
    while "--" in out:
        out = out.replace("--", "-")
    return out.strip("-") or "obraz"


def crop_4x5(im: Image.Image) -> Image.Image:
    w, h = im.size
    target = OUT_W / OUT_H
    if w / h > target:
        nw = int(round(h * target))
        return im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    nh = int(round(w / target))
    return im.crop((0, 0, w, nh))


def main() -> int:
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    known = {c["id"] for c in data["categories"]}
    for cat in CATEGORIES:
        if cat["id"] not in known:
            data["categories"].append(cat)

    used_slugs = {i["slug"] for i in data["items"]}
    next_id = max((i["id"] for i in data["items"]), default=0) + 1

    missing = []
    added = 0
    for stem, (cat_id, title) in ITEMS.items():
        src = next(iter(INBOX.glob(f"{stem}.*")), None)
        if not src:
            missing.append(stem)
            continue
        slug = slugify(title)
        if slug in used_slugs:
            slug = f"{slug}-{next_id}"
        dst = ROOT / "img" / f"{slug}.webp"
        with Image.open(src) as im:
            im = crop_4x5(im.convert("RGB")).resize((OUT_W, OUT_H), Image.LANCZOS)
        im.save(dst, "WEBP", quality=QUALITY, method=6)
        data["items"].append({
            "id": next_id,
            "slug": slug,
            "title": title,
            "desc": "",
            "category": cat_id,
            "file": f"img/{slug}.webp",
            "new": True,
            "active": True,
            "uses": 0,
            "created": date.today().isoformat(),
        })
        used_slugs.add(slug)
        next_id += 1
        added += 1
        print(f"  + {cat_id:<10} {slug:<26} {title}")

    if missing:
        print("× не найдены:", ", ".join(missing))

    data["updated"] = date.today().isoformat()
    CATALOG.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nдобавлено: {added}, записей в каталоге: {len(data['items'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
