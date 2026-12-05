# -*- coding: utf-8 -*-
"""Готовит ассеты для правок: выровненный «до» и OG-обложку 1200x630."""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(BASE, "img")

# ---------- 1. выровненный «до» ----------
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

# тёплое свечение
glow = Image.new("L", (OW, OH), 0)
gd = ImageDraw.Draw(glow)
gd.ellipse([-260, -460, 720, 220], fill=90)
gd.ellipse([760, -320, 1520, 300], fill=55)
glow = glow.filter(ImageFilter.GaussianBlur(170))
warm = Image.new("RGB", (OW, OH), (201, 168, 106))
og.paste(warm, (0, 0), glow.point(lambda v: int(v * 0.30)))

font_dir = r"C:\Windows\Fonts"
f_brand = ImageFont.truetype(os.path.join(font_dir, "georgiab.ttf"), 34)
f_h = ImageFont.truetype(os.path.join(font_dir, "georgia.ttf"), 52)
f_h_i = ImageFont.truetype(os.path.join(font_dir, "georgiai.ttf"), 52)
f_s = ImageFont.truetype(os.path.join(font_dir, "segoeui.ttf"), 24)
f_p = ImageFont.truetype(os.path.join(font_dir, "georgiab.ttf"), 40)
f_small = ImageFont.truetype(os.path.join(font_dir, "segoeui.ttf"), 18)

CREAM = (243, 239, 231)
GOLD = (201, 168, 106)
GOLD_L = (233, 211, 160)


def card(src, x, y):
    im = Image.open(os.path.join(IMG, src)).convert("RGB").resize((300, 375), Image.LANCZOS)
    og.paste(im, (x, y))
    d.rectangle([x, y, x + 299, y + 374], outline=(201, 168, 106, 90), width=1)
    return x, y


card("do-aligned.webp", 640, 150)
card("posle.webp", 960, 150)

# плашки «до / после»
for label, x in (("ДО", 560), ("ПОСЛЕ", 880)):
    tw = d.textlength(label, font=f_small)
    d.rounded_rectangle([x + 12, 162, x + 12 + tw + 20, 192], radius=8, fill=(11, 11, 13, 200),
                        outline=(201, 168, 106, 130), width=1)
    d.text((x + 22, 168), label, font=f_small, fill=GOLD_L)

d.text((64, 96), "MIRANA", font=f_brand, fill=GOLD_L)
d.text((64, 190), "Ваш портрет", font=f_h, fill=CREAM)
d.text((64, 250), "в готовом образе", font=f_h_i, fill=GOLD_L)
d.text((64, 340), "Одно селфи — и вы в образе.", font=f_s, fill=(184, 177, 163))
d.text((64, 380), "В образе, но с вашим лицом.", font=f_s, fill=(184, 177, 163))
d.text((64, 468), "от 26 ₽", font=f_p, fill=CREAM)
d.text((64 + d.textlength("от 26 ₽", font=f_p) + 14, 484), "за кадр", font=f_s, fill=(184, 177, 163))
d.line([(64, 540), (1136, 540)], fill=(201, 168, 106, 70), width=1)
d.text((64, 558), "нейрофотосессия · 70 образов в каталоге · 30 секунд", font=f_small, fill=(138, 130, 114))

og.save(os.path.join(IMG, "og-cover.jpg"), "JPEG", quality=88, optimize=True)
print("og-cover.jpg", round(os.path.getsize(os.path.join(IMG, "og-cover.jpg")) / 1024, 1), "KB")

