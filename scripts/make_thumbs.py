# -*- coding: utf-8 -*-
"""Миниатюры 264x330 для киноленты под героем."""
import os

from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(BASE, "img")
OUT = os.path.join(IMG, "thumbs")
os.makedirs(OUT, exist_ok=True)

NAMES = [
    "len-i-shtory", "kashmir", "osennij-park", "fotobudka",
    "semejnyj-portret", "maminy-obyatiya", "papina-opora", "plechom-k-plechu",
    "noch-u-okna", "zimnij", "klassicheskij", "yuvelirnyj",
]

total = 0
for name in NAMES:
    src = os.path.join(IMG, name + ".webp")
    dst = os.path.join(OUT, name + ".webp")
    im = Image.open(src).convert("RGB")
    w, h = im.size
    target = 0.8
    if w / h > target:
        nw = int(round(h * target))
        left = (w - nw) // 2
        im = im.crop((left, 0, left + nw, h))
    elif w / h < target:
        nh = int(round(w / target))
        top = (h - nh) // 2
        im = im.crop((0, top, w, top + nh))
    im = im.resize((264, 330), Image.LANCZOS)
    im.save(dst, "WEBP", quality=78, method=6)
    size = os.path.getsize(dst)
    total += size
    print(f"{name:18} {size/1024:5.1f} KB")

print("итого", round(total / 1024, 1), "KB")
