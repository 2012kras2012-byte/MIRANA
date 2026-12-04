# -*- coding: utf-8 -*-
"""
Контактный лист: все сгенерированные кадры одной картинкой.

    python scripts/make_contact.py

Результат: img/_review/contact.jpg (сетка 4 в ряд, с номерами и именами).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "img" / "_raw"
OUT = ROOT / "img" / "_review" / "contact.jpg"

COLS, TW, TH = 4, 320, 400
GAP, CAPTION = 16, 46
BG = (11, 11, 13)
GOLD = (233, 211, 160)
BORDER = (60, 55, 45)


def load_font(size: int):
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        for base in (Path("C:/Windows/Fonts"), Path("/usr/share/fonts/truetype/dejavu")):
            path = base / name
            if path.exists():
                try:
                    return ImageFont.truetype(str(path), size)
                except OSError:
                    continue
    return ImageFont.load_default()


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="photo-prompts.json")
    parser.add_argument("--out", default="img/_review/contact.jpg")
    args = parser.parse_args()

    manifest_path = ROOT / args.manifest
    out_path = ROOT / args.out

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    items = [i for i in manifest["items"] if (RAW / f"{i['name']}.png").exists()]
    if not items:
        print("Нет кадров в img/_raw — сначала сгенерируйте: python scripts/ofox_gen.py --yes")
        return 1

    rows = (len(items) + COLS - 1) // COLS
    width = COLS * TW + GAP * (COLS + 1)
    height = rows * (TH + CAPTION) + GAP * (rows + 1)

    canvas = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    font = load_font(22)

    for index, item in enumerate(items):
        with Image.open(RAW / f"{item['name']}.png") as src:
            tile = src.convert("RGB").resize((TW, TH), Image.LANCZOS)
        row, col = divmod(index, COLS)
        x = GAP + col * (TW + GAP)
        y = GAP + row * (TH + CAPTION + GAP)
        draw.text((x, y + 8), f"{index + 1}. {item['name']}", font=font, fill=GOLD)
        canvas.paste(tile, (x, y + CAPTION))
        draw.rectangle([x, y + CAPTION, x + TW - 1, y + CAPTION + TH - 1], outline=BORDER)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "JPEG", quality=86, optimize=True)
    print(f"Контактный лист: {out_path}  ({canvas.width}×{canvas.height}, {len(items)} кадров)")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(main())
