# -*- coding: utf-8 -*-
"""Одноразовая правка: боевой домен GitHub Pages в мета-тегах index.html."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "index.html"
BASE = "https://2012kras2012-byte.github.io/MIRANA"

text = HTML.read_text(encoding="utf-8")
before = text

text = text.replace("https://mirana.example", BASE)
# страница лежит в корне репозитория — канонический адрес без «/semejnaya-.../»
text = text.replace(f"{BASE}/semejnaya-nejrofotosessiya/", f"{BASE}/")
# каталог живёт на этой же странице — ведём на якорь, а не на несуществующий URL
text = text.replace(f"{BASE}/nejrofotosessii/", f"{BASE}/#obrasy")
# og:image должен быть абсолютным
text = text.replace(
    '<meta property="og:image" content="img/len-i-shtory.webp">',
    f'<meta property="og:image" content="{BASE}/img/len-i-shtory.webp">',
)

HTML.write_text(text, encoding="utf-8")
print("замен:", before.count("https://mirana.example"), "| файл обновлён")
for line in text.splitlines():
    if "canonical" in line or "og:image" in line or '"item"' in line:
        print(" ", line.strip())
