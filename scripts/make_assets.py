# -*- coding: utf-8 -*-
"""Ассеты сайта: выровненный «до» (по флагу --realign) и OG-обложка 1200x630.

    python scripts/make_assets.py              # только OG-обложка
    python scripts/make_assets.py --realign    # ещё и пересобрать do-aligned.webp

Обложка — сплит «до / после», как ползунок в первом экране.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(BASE, "img")

# ---------- 1. выровненный «до» ----------
if "--realign" in sys.argv:
    do = Image.open(os.path.join(IMG, "do.webp")).convert("RGB")
    W, H = do.size  # 900x1125

    # глаза: в do ~ (455, 350), в posle ~ (460, 330); размер лица в posle ~ на 8.7% больше
    k = 1.087
    sw, sh = int(round(W * k)), int(round(H * k))
    scaled = do.resize((sw, sh), Image.LANCZOS)
    paste_x = int(round(460 - 455 * k))
    paste_y = int(round(330 - 350 * k))
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    canvas.paste(scaled, (paste_x, paste_y))
    canvas.save(os.path.join(IMG, "do-aligned.webp"), "WEBP", quality=84, method=6)
    print("do-aligned.webp", round(os.path.getsize(os.path.join(IMG, "do-aligned.webp")) / 1024, 1), "KB")

# ---------- 2. OG-обложка ----------
OW, OH = 1200, 630
og = Image.new("RGB", (OW, OH), (11, 11, 13))
d = ImageDraw.Draw(og, "RGBA")

glow = Image.new("L", (OW, OH), 0)
gd = ImageDraw.Draw(glow)
gd.ellipse([-260, -460, 720, 220], fill=90)
gd.ellipse([760, -320, 1520, 300], fill=55)
glow = glow.filter(ImageFilter.GaussianBlur(170))
warm = Image.new("RGB", (OW, OH), (201, 168, 106))
og.paste(warm, (0, 0), glow.point(lambda v: int(v * 0.30)))

font_dir = r"C:\Windows\Fonts"
f_brand = ImageFont.truetype(os.path.join(font_dir, "georgiab.ttf"), 32)
f_h = ImageFont.truetype(os.path.join(font_dir, "georgia.ttf"), 48)
f_hi = ImageFont.truetype(os.path.join(font_dir, "georgiai.ttf"), 48)
f_s = ImageFont.truetype(os.path.join(font_dir, "segoeui.ttf"), 22)
f_p = ImageFont.truetype(os.path.join(font_dir, "georgiab.ttf"), 38)
f_small = ImageFont.truetype(os.path.join(font_dir, "segoeui.ttf"), 17)

CREAM = (243, 239, 231)
GOLD_L = (233, 211, 160)
BODY = (184, 177, 163)
DIM = (138, 130, 114)

# картинка: сплит до/после
IW, IH = 480, 600
IX, IY = 676, 15
do_img = Image.open(os.path.join(IMG, "do-aligned.webp")).convert("RGB").resize((IW, IH), Image.LANCZOS)
af_img = Image.open(os.path.join(IMG, "posle.webp")).convert("RGB").resize((IW, IH), Image.LANCZOS)
split = af_img.copy()
cut = int(IW * 0.55)
split.paste(do_img.crop((0, 0, cut, IH)), (0, 0))
og.paste(split, (IX, IY))

d.rectangle([IX, IY, IX + IW - 1, IY + IH - 1], outline=(201, 168, 106, 90), width=1)
d.line([(IX + cut, IY), (IX + cut, IY + IH)], fill=(255, 255, 255, 200), width=2)

for label, x in (("ДО", IX + 14), ("ПОСЛЕ", IX + IW - 14)):
    tw = d.textlength(label, font=f_small)
    bx = x if label == "ДО" else x - tw - 20
    d.rounded_rectangle([bx, IY + IH - 40, bx + tw + 20, IY + IH - 12], radius=8,
                        fill=(11, 11, 13, 205), outline=(255, 255, 255, 60), width=1)
    d.text((bx + 10, IY + IH - 36), label, font=f_small, fill=GOLD_L)

# текст
d.text((56, 78), "MIRANA", font=f_brand, fill=GOLD_L)
d.text((56, 158), "Ваш портрет", font=f_h, fill=CREAM)
d.text((56, 214), "в готовом образе", font=f_hi, fill=GOLD_L)
d.text((56, 310), "Одно селфи — и вы в образе.", font=f_s, fill=BODY)
d.text((56, 344), "В образе, но с вашим лицом.", font=f_s, fill=BODY)
d.text((56, 412), "от 26 ₽", font=f_p, fill=CREAM)
d.text((56 + d.textlength("от 26 ₽", font=f_p) + 12, 428), "за кадр", font=f_s, fill=BODY)
d.line([(56, 500), (620, 500)], fill=(201, 168, 106, 70), width=1)
d.text((56, 518), "нейрофотосессия · 70 образов · 30 секунд", font=f_small, fill=DIM)

og.save(os.path.join(IMG, "og-cover.jpg"), "JPEG", quality=88, optimize=True)
print("og-cover.jpg", round(os.path.getsize(os.path.join(IMG, "og-cover.jpg")) / 1024, 1), "KB")
