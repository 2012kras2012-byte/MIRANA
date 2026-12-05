# -*- coding: utf-8 -*-
"""Скачивает Cormorant Garamond (кириллица + латиница) для локального хостинга."""
import os
import re
import urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(BASE, "fonts")
os.makedirs(FONTS, exist_ok=True)

css = open(os.path.join(BASE, "cg.css"), encoding="utf-8").read()
ua = {"User-Agent": "Mozilla/5.0"}

# блоки вида: /* subset */ @font-face { ... }
blocks = re.findall(r"/\* ([\w-]+) \*/\s*@font-face \{(.*?)\}", css, re.S)
want = {"cyrillic", "latin"}
wanted_weights = {("normal", "400"), ("normal", "500"), ("italic", "400")}

out = []
for subset, body in blocks:
    if subset not in want:
        continue
    style = re.search(r"font-style: (\w+)", body).group(1)
    weight = re.search(r"font-weight: (\d+)", body).group(1)
    url = re.search(r"url\((\S+?)\)", body).group(1)
    if (style, weight) not in wanted_weights:
        continue
    name = f"cormorant-{weight}{'-italic' if style == 'italic' else ''}-{subset}.woff2"
    path = os.path.join(FONTS, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers=ua)
        with urllib.request.urlopen(req, timeout=30) as r, open(path, "wb") as f:
            f.write(r.read())
    size = os.path.getsize(path)
    rng = re.search(r"unicode-range: ([^;]+);", body).group(1)
    out.append((name, style, weight, rng, size))
    print(f"{name:42} {size/1024:5.1f} KB")

print("total", round(sum(o[4] for o in out) / 1024, 1), "KB")
