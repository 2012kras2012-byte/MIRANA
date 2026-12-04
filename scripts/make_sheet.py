# -*- coding: utf-8 -*-
"""Контактные листы для папки inbox: подписи с именами файлов."""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "inbox"
OUT = ROOT / "img" / "_review"

COLS, TW, TH = 6, 260, 325
GAP, CAPTION = 10, 34
PER_SHEET = 24


def font(size: int):
    for name in ("segoeui.ttf", "arial.ttf"):
        path = Path("C:/Windows/Fonts") / name
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                pass
    return ImageFont.load_default()


def main() -> int:
    files = sorted(p for p in INBOX.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})
    if not files:
        print("inbox пуст")
        return 1

    f = font(18)
    OUT.mkdir(parents=True, exist_ok=True)
    sheets = 0
    for start in range(0, len(files), PER_SHEET):
        chunk = files[start:start + PER_SHEET]
        rows = (len(chunk) + COLS - 1) // COLS
        width = COLS * TW + GAP * (COLS + 1)
        height = rows * (TH + CAPTION) + GAP * (rows + 1)
        canvas = Image.new("RGB", (width, height), (11, 11, 13))
        draw = ImageDraw.Draw(canvas)
        for index, path in enumerate(chunk):
            try:
                with Image.open(path) as im:
                    tile = im.convert("RGB")
                    w, h = tile.size
                    target = TW / TH
                    if w / h > target:
                        nw = int(h * target)
                        tile = tile.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
                    else:
                        nh = int(w / target)
                        tile = tile.crop((0, 0, w, nh))
                    tile = tile.resize((TW, TH), Image.LANCZOS)
            except Exception as exc:  # noqa: BLE001
                print("×", path.name, exc)
                continue
            row, col = divmod(index, COLS)
            x = GAP + col * (TW + GAP)
            y = GAP + row * (TH + CAPTION + GAP)
            draw.text((x, y + 8), path.stem, font=f, fill=(233, 211, 160))
            canvas.paste(tile, (x, y + CAPTION))
        sheets += 1
        out = OUT / f"inbox-{sheets}.jpg"
        canvas.save(out, "JPEG", quality=84, optimize=True)
        print("лист:", out, canvas.size)
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(main())
