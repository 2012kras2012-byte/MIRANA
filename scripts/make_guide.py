# -*- coding: utf-8 -*-
"""
Готовит кадры для блока «какие фото подойдут».

Берёт оригиналы из img/_raw по манифесту guide-prompts.json, режет в 4:5,
уменьшает до 640×800 и кладёт в img/guide/.

    python scripts/make_guide.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "img" / "_raw"
MANIFEST = ROOT / "guide-prompts.json"
OUT_W, OUT_H = 640, 800


def crop_4x5(im: Image.Image) -> Image.Image:
    w, h = im.size
    target = OUT_W / OUT_H
    if w / h > target:
        new_w = int(round(h * target))
        left = (w - new_w) // 2
        return im.crop((left, 0, left + new_w, h))
    new_h = int(round(w / target))
    top = (h - new_h) // 2
    return im.crop((0, top, w, top + new_h))


def main() -> int:
    items = json.loads(MANIFEST.read_text(encoding="utf-8"))["items"]
    total = 0
    for item in items:
        src = RAW / f"{item['name']}.png"
        dst = ROOT / item["file"]
        if not src.exists():
            print(f"× нет оригинала {src.name}")
            continue
        with Image.open(src) as im:
            im = crop_4x5(im.convert("RGB")).resize((OUT_W, OUT_H), Image.LANCZOS)
        dst.parent.mkdir(parents=True, exist_ok=True)
        im.save(dst, "WEBP", quality=80, method=6)
        kb = dst.stat().st_size / 1024
        total += kb
        print(f"  ✓ {dst.relative_to(ROOT)}  {kb:.0f} КБ")
    print(f"\nИтого: {total:.0f} КБ")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(main())
