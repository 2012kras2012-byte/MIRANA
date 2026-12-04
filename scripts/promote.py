# -*- coding: utf-8 -*-
"""
Переносит проверенные кадры из img/_raw/ на сайт.

Делает из исходника PNG (1024×1280) ровно 900×1125, кадрирует по центру до 4:5,
сохраняет WebP ~82 качества в img/<имя>.webp — и только потом прогоняет
проверку check_images.py.

Примеры:
    python scripts/promote.py len-i-shtory kashmir --yes
    python scripts/promote.py --all --yes
    python scripts/promote.py --all --yes --push

Без --yes ничего не пишет: сначала показывает, что и сколько весит.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "img" / "_raw"
SITE = ROOT / "img"
OUT_W, OUT_H = 900, 1125
TARGET = OUT_W / OUT_H
QUALITY = 82
MAX_KB = 200


def crop_to_4x5(im: Image.Image) -> Image.Image:
    w, h = im.size
    if abs(w / h - TARGET) <= 0.002:
        return im
    if w / h > TARGET:                      # слишком широкий — режем бока
        new_w = int(round(h * TARGET))
        left = (w - new_w) // 2
        return im.crop((left, 0, left + new_w, h))
    new_h = int(round(w / TARGET))          # слишком высокий — режем верх/низ
    top = (h - new_h) // 2
    return im.crop((0, top, w, top + new_h))


def kb(path: Path) -> float:
    return path.stat().st_size / 1024


def convert(name: str, quality: int) -> tuple[Path, float, float] | None:
    src = RAW / f"{name}.png"
    if not src.exists():
        print(f"  × {name}: нет {src}")
        return None
    before = kb(src)
    with Image.open(src) as im:
        im = crop_to_4x5(im.convert("RGB"))
        im = im.resize((OUT_W, OUT_H), Image.LANCZOS)
        dst = SITE / f"{name}.webp"
        im.save(dst, "WEBP", quality=quality, method=6)
    return dst, before, kb(dst)


def main() -> int:
    parser = argparse.ArgumentParser(description="Перенос кадров на сайт")
    parser.add_argument("names", nargs="*", help="имена образов (без .png)")
    parser.add_argument("--all", action="store_true", help="все, что есть в img/_raw")
    parser.add_argument("--quality", type=int, default=QUALITY)
    parser.add_argument("--yes", action="store_true", help="записать файлы")
    parser.add_argument("--push", action="store_true", help="git add/commit/push после переноса")
    args = parser.parse_args()

    names = list(args.names)
    if args.all:
        names = sorted(p.stem for p in RAW.glob("*.png"))
    if not names:
        print("Укажите имена образов или --all. Что готово — покажет --list:")
        print("  python scripts/ofox_gen.py --list")
        return 2

    names = [n[:-4] if n.endswith(".png") else n for n in names]

    print(f"\nПереношу {len(names)} кадр(ов) → {SITE} ({OUT_W}×{OUT_H}, WebP q{args.quality})\n")
    plan = []
    for name in names:
        src = RAW / f"{name}.png"
        if not src.exists():
            print(f"  × {name:<22} нет исходника")
            continue
        with Image.open(src) as im:
            w, h = im.size
        plan.append((name, w, h, kb(src)))
        print(f"  · {name:<22} {w}×{h}  {kb(src):.0f} КБ")

    if not plan:
        print("\nНечего переносить.")
        return 1

    if not args.yes:
        print("\nЭто план. Добавьте --yes, чтобы перезаписать файлы в img/.")
        return 4

    print()
    written = []
    for name, _, _, _ in plan:
        result = convert(name, args.quality)
        if not result:
            continue
        dst, before, after = result
        flag = "" if after <= MAX_KB else "  ← больше 200 КБ, понизьте --quality"
        print(f"  ✓ {name:<22} {before:5.0f} КБ → {after:4.0f} КБ WebP{flag}")
        written.append(name)

    print(f"\nГотово: {len(written)} файл(ов).")

    check = ROOT / "scripts" / "check_images.py"
    if check.exists():
        print("\nПроверка:")
        subprocess.run([sys.executable, str(check)], check=False)

    if args.push:
        print("\nGit:")
        try:
            subprocess.run(["git", "add", "img"], cwd=ROOT, check=True)
            subprocess.run(["git", "commit", "-m",
                            f"фото: {', '.join(written)}"], cwd=ROOT, check=True)
            subprocess.run(["git", "push"], cwd=ROOT, check=True)
            print("Запушено.")
        except Exception as exc:  # noqa: BLE001
            print(f"git не сработал: {exc}")
            return 1

    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(main())
