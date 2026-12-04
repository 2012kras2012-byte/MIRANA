# -*- coding: utf-8 -*-
"""
Проверка изображений лендинга MIRANA перед публикацией.

Смотрит все <img src> из index.html и сверяет с требованиями:
  • файл существует и лежит там, куда ссылается разметка;
  • пропорции 4:5 (±1%);
  • размер не меньше 900×1125;
  • формат WebP или JPEG;
  • вес до 250 КБ (первый экран — до 150 КБ);
  • имя файла строчными буквами.

Запуск:
    python scripts/check_images.py
Код возврата 1, если есть ошибки — удобно для проверки перед пушем.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    print("Нужен Pillow: python -m pip install pillow")
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "index.html"

RATIO = 4 / 5
RATIO_TOL = 0.012
MIN_W, MIN_H = 900, 1125
MAX_KB = 250
MAX_KB_HERO = 150
HERO = {"img/do.webp", "img/posle.webp"}
# превью в блоке «какие фото подойдут» — намеренно меньше
SMALL = "img/guide/"
SMALL_MIN = (600, 750)


def human(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def main() -> int:
    if not HTML.exists():
        print(f"Не найден {HTML}")
        return 2

    html = HTML.read_text(encoding="utf-8")
    srcs = sorted(set(re.findall(r'<img[^>]+src="([^"]+)"', html)))

    if not srcs:
        print("В index.html не найдено ни одного <img src>")
        return 2

    rows: list[tuple[str, str, str, str]] = []
    errors: list[str] = []
    warns: list[str] = []

    for src in srcs:
        path = (ROOT / src).resolve()
        hero = src in HERO
        limit = MAX_KB_HERO if hero else MAX_KB

        if not path.exists():
            rows.append((src, "—", "—", "НЕТ ФАЙЛА"))
            errors.append(f"{src}: файла нет по пути {path}")
            continue

        size_bytes = path.stat().st_size
        kb = size_bytes / 1024
        try:
            with Image.open(path) as im:
                w, h = im.size
                fmt = (im.format or "?").upper()
        except Exception as exc:  # noqa: BLE001
            rows.append((src, "—", f"{kb:.0f}", f"НЕ ЧИТАЕТСЯ: {exc}"))
            errors.append(f"{src}: не открывается как изображение ({exc})")
            continue

        problems: list[str] = []
        ratio = w / h if h else 0
        min_w, min_h = SMALL_MIN if src.startswith(SMALL) else (MIN_W, MIN_H)
        if abs(ratio - RATIO) > RATIO_TOL:
            problems.append("пропорции не 4:5")
        if w < min_w or h < min_h:
            problems.append(f"мелко ({w}×{h})")
        if fmt not in {"WEBP", "JPEG"}:
            problems.append(f"формат {fmt}")
        if kb > limit:
            problems.append(f"вес {kb:.0f} КБ > {limit}")
        if path.name != path.name.lower():
            problems.append("в имени есть заглавные буквы")

        status = "OK" if not problems else "; ".join(problems)
        rows.append((src, f"{w}×{h}", f"{kb:.0f}", status))

        for p in problems:
            errors.append(f"{src}: {p}")

    # лишние файлы в img/
    img_dir = ROOT / "img"
    if img_dir.is_dir():
        used = {Path(s).name for s in srcs}
        extra = sorted(
            f.name for f in img_dir.iterdir()
            if f.is_file() and not f.name.startswith(".") and f.name not in used
        )
        for name in extra:
            warns.append(f"img/{name}: не используется на странице")

    name_w = max([len(r[0]) for r in rows] + [10])
    print()
    print(f"{'файл':<{name_w}}  {'размер':<11} {'КБ':>4}  статус")
    print("-" * (name_w + 32))
    for name, size, kb, status in rows:
        print(f"{name:<{name_w}}  {size:<11} {kb:>4}  {status}")

    print()
    print(f"Всего изображений: {len(rows)}  ·  ошибок: {len(errors)}  ·  предупреждений: {len(warns)}")

    if warns:
        print("\nПредупреждения:")
        for w in warns:
            print(f"  · {w}")

    if errors:
        print("\nОшибки (до публикации исправить):")
        for e in errors:
            print(f"  × {e}")
        print("\nПодробные требования — PHOTO-PROMPTS.md, раздел 7.")
        return 1

    total_kb = sum(
        (ROOT / s).stat().st_size / 1024 for s in srcs if (ROOT / s).exists()
    )
    print(f"\nВсё в порядке. Общий вес картинок: {total_kb:.0f} КБ.")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(main())
