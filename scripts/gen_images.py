# -*- coding: utf-8 -*-
"""
Генератор плейсхолдер-изображений для лендинга MIRANA.

Задача: дать странице настоящую «фотографическую» фактуру, пока в каталоге нет
реальных работ. Каждое изображение — не рисунок человека, а атмосфера образа:
свет, ткань, глубина кадра, зерно. Когда появятся кадры из студии, достаточно
положить их в img/ с теми же именами (4:5, длинная сторона от 900 px).

Запуск:
    python scripts/gen_images.py            # все образы
    python scripts/gen_images.py --sheet    # плюс контактный лист img/_sheet.jpg
"""

from __future__ import annotations

import argparse
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 900, 1125
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "img")


# ---------------------------------------------------------------- утилиты

def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def vgrad(w, h, top, bottom, power=0.92) -> Image.Image:
    a, b = np.array(hex_rgb(top), float), np.array(hex_rgb(bottom), float)
    t = (np.linspace(0.0, 1.0, h) ** power)[:, None, None]
    arr = a[None, None, :] * (1 - t) + b[None, None, :] * t
    return Image.fromarray(np.repeat(arr, w, axis=1).astype(np.uint8), "RGB")


def radial(size, center, radius, color, strength=1.0, power=2.4):
    w, h = size
    cx, cy = center
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / radius
    a = np.clip(1 - d, 0, 1) ** power * strength
    rgb = np.array(hex_rgb(color), float)[None, None, :]
    return Image.fromarray(np.clip(rgb * a[:, :, None], 0, 255).astype(np.uint8), "RGB")


def soft_rect(size, box, radius, color, strength=1.0):
    """Мягкое окно/полоса света."""
    w, h = size
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=radius, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(radius * 0.85))
    arr = np.asarray(m, float)[:, :, None] / 255.0 * strength
    rgb = np.array(hex_rgb(color), float)[None, None, :]
    return Image.fromarray(np.clip(rgb * arr, 0, 255).astype(np.uint8), "RGB")


def screen(base, glow):
    a = np.asarray(base, float)
    b = np.asarray(glow, float)
    out = 255 - (255 - a) * (255 - b) / 255.0
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def folds(img, seed, direction="v", freq=3.0, amount=0.18, color="#FFE2BA", blur_frac=0.09):
    """Мягкие складки ткани / тюля."""
    w, h = img.size
    rng = np.random.default_rng(seed)
    if direction == "h":
        n, axis_len = h, h
    else:
        n, axis_len = w, w
    t = np.arange(n, dtype=float) / n
    phase = rng.uniform(0, math.tau)
    band = (np.sin(t * math.tau * freq + phase) * 0.5 + 0.5) ** 1.7
    if direction == "h":
        band_img = np.repeat(band[:, None], w, axis=1)
    else:
        band_img = np.repeat(band[None, :], h, axis=0)
    band_img = np.asarray(
        Image.fromarray((band_img * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(max(2.0, axis_len * blur_frac))
        ),
        float,
    ) / 255.0
    arr = np.asarray(img, float)
    tint = np.array(hex_rgb(color), float)[None, None, :]
    light = arr * (1 - amount) + (arr * 0.42 + tint * 0.58) * amount
    out = arr * (1 - band_img[:, :, None]) + light * band_img[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def bokeh(img, seed, count=14, color="#FFD296", strength=0.30, area=0.75):
    w, h = img.size
    rng = random.Random(seed)
    layer = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        cx, cy = rng.uniform(-0.05, 1.05) * w, rng.uniform(0, area) * h
        r = rng.uniform(w * 0.006, w * 0.030)
        a = rng.uniform(0.2, 1.0)
        c = tuple(int(v * a) for v in hex_rgb(color))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
    layer = layer.filter(ImageFilter.GaussianBlur(w * 0.010))
    arr = np.asarray(img, float) + np.asarray(layer, float) * strength
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def grade(img, tint="#FFC482", amount=0.10, contrast=1.06):
    arr = np.asarray(img, float) / 255.0
    t = np.array(hex_rgb(tint), float)[None, None, :] / 255.0
    arr = arr * (1 - amount) + (arr * 0.5 + t * 0.5) * amount
    arr = (arr - 0.5) * contrast + 0.5
    return Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), "RGB")


def vignette(img, strength=0.55, power=2.0):
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w / 2) / (w * 0.62)
    ny = (yy - h / 2) / (h * 0.62)
    d = np.clip(np.sqrt(nx**2 + ny**2) / 1.25, 0, 1)
    mask = (1 - strength * d**power)[:, :, None]
    return Image.fromarray(
        np.clip(np.asarray(img, float) * mask, 0, 255).astype(np.uint8), "RGB"
    )


def grain(img, amount=3.0, seed=1):
    rng = np.random.default_rng(seed)
    arr = np.asarray(img, float) + rng.normal(0, amount, (img.height, img.width, 1))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------- сцены

def beam(size, angle=34.0, offset=0.0, width=0.30, color="#FFEFD2", strength=0.22, blur=0.06):
    """Наклонная полоса света — даёт кадру направление и «объём»."""
    w, h = size
    diag = int(math.hypot(w, h))
    m = Image.new("L", (diag, diag), 0)
    bw = width * w
    c = diag / 2 + offset * w
    ImageDraw.Draw(m).rectangle([c - bw / 2, 0, c + bw / 2, diag], fill=255)
    m = m.rotate(angle, resample=Image.BICUBIC, expand=False)
    m = m.crop(((diag - w) // 2, (diag - h) // 2, (diag - w) // 2 + w, (diag - h) // 2 + h))
    m = m.filter(ImageFilter.GaussianBlur(max(3.0, blur * w)))
    arr = np.asarray(m, float)[:, :, None] / 255.0 * strength
    rgb = np.array(hex_rgb(color), float)[None, None, :]
    return Image.fromarray(np.clip(rgb * arr, 0, 255).astype(np.uint8), "RGB")


def scene(sp):
    w, h = W, H
    img = vgrad(w, h, sp["top"], sp["bot"], sp.get("power", 0.92))
    for g in sp.get("glows", []):
        img = screen(img, radial((w, h), (g[0] * w, g[1] * h), g[2] * w, g[3], g[4]))
    for r in sp.get("rects", []):
        x0, y0, x1, y1 = r[0]
        img = screen(img, soft_rect((w, h), (x0 * w, y0 * h, x1 * w, y1 * h),
                                    r[1] * w, r[2], r[3]))
    if sp.get("folds"):
        f = sp["folds"]
        img = folds(img, sp["seed"], f.get("dir", "v"), f.get("freq", 3.0),
                    f.get("amount", 0.18), f.get("color", "#FFE2BA"))
    b = sp.get("beam", {})
    if b is not False:
        img = screen(img, beam((w, h), b.get("angle", 34.0), b.get("offset", 0.0),
                               b.get("width", 0.26), b.get("color", "#FFEFD2"),
                               b.get("strength", 0.13), b.get("blur", 0.075)))
    if sp.get("bokeh"):
        b = sp["bokeh"]
        img = bokeh(img, sp["seed"] + 1, b.get("count", 14), b.get("color", "#FFD296"),
                    b.get("strength", 0.30), b.get("area", 0.75))
    img = grade(img, sp.get("tint", "#FFC482"), sp.get("warmth", 0.10),
                sp.get("contrast", 1.06))
    img = vignette(img, sp.get("vig", 0.55))
    return grain(img, sp.get("grain", 3.0), sp["seed"])


SCENES = {
    # ---------- семья ----------
    "len-i-shtory": dict(
        top="#2C2319", bot="#0A0908", seed=3, vig=0.40, warmth=0.16, contrast=1.02,
        glows=[(0.34, 0.24, 0.85, "#F7E4C2", 0.85), (0.9, 0.95, 0.6, "#20262E", 0.5)],
        rects=[((0.20, -0.05, 0.48, 0.95), 0.05, "#FFEBCB", 0.30)],
        folds=dict(dir="v", freq=3.4, amount=0.20, color="#FFE7C6"),
        bokeh=dict(count=9, strength=0.18)),
    "semejnyj-portret": dict(
        top="#241C16", bot="#090807", seed=5, vig=0.52, warmth=0.12,
        glows=[(0.62, 0.18, 0.75, "#F2D2A4", 0.75)],
        folds=dict(dir="h", freq=2.6, amount=0.14, color="#F0D0A8"),
        bokeh=dict(count=12, strength=0.26)),
    "kashmir": dict(
        top="#3C2F22", bot="#0F0B08", seed=7, vig=0.50, warmth=0.20, contrast=1.05,
        glows=[(0.26, 0.30, 0.70, "#FFDFB6", 0.95), (0.85, 0.80, 0.55, "#3A2C1E", 0.6)],
        folds=dict(dir="v", freq=2.1, amount=0.24, color="#FFD9A8"),
        bokeh=dict(count=8, strength=0.22)),
    "fotobudka": dict(
        top="#3A1E1C", bot="#0D0707", seed=11, vig=0.62, warmth=0.10, contrast=1.08,
        glows=[(0.68, 0.22, 0.62, "#FFD6AC", 0.85), (0.2, 0.1, 0.5, "#7A3320", 0.5)],
        bokeh=dict(count=22, strength=0.40, color="#FFC078"),
        folds=dict(dir="h", freq=3.6, amount=0.10, color="#FFCDA0")),
    "osennij-park": dict(
        top="#332619", bot="#0C0906", seed=13, vig=0.55, warmth=0.22, contrast=1.04,
        glows=[(0.82, 0.12, 0.95, "#F6CC8E", 0.75), (0.15, 0.85, 0.7, "#4A2E18", 0.55)],
        bokeh=dict(count=26, strength=0.34, color="#FFB865", area=0.9)),
    "maminy-obyatiya": dict(
        top="#2E2320", bot="#0B0908", seed=17, vig=0.48, warmth=0.16,
        glows=[(0.20, 0.22, 0.66, "#F9E0BE", 1.0)],
        folds=dict(dir="v", freq=2.8, amount=0.16, color="#FFE3C4"),
        bokeh=dict(count=7, strength=0.18)),

    # ---------- мама и ребёнок ----------
    "piony": dict(
        top="#3C2B28", bot="#0F0A09", seed=19, vig=0.48, warmth=0.14,
        glows=[(0.7, 0.22, 0.6, "#FFD8CE", 0.9), (0.25, 0.75, 0.55, "#5A2B28", 0.5)],
        bokeh=dict(count=18, strength=0.30, color="#FFCFC4"),
        folds=dict(dir="v", freq=4.2, amount=0.12, color="#FFDCD2")),
    "utro": dict(
        top="#40362B", bot="#14100C", seed=23, vig=0.36, warmth=0.22, contrast=1.0,
        glows=[(0.14, 0.10, 0.95, "#FFF2DC", 1.0)],
        rects=[((0.02, 0.00, 0.40, 0.62), 0.03, "#FFF6E6", 0.30)],
        folds=dict(dir="h", freq=1.8, amount=0.16, color="#FFEBD3")),
    "zimnij": dict(
        top="#232A31", bot="#090B0D", seed=29, vig=0.55, warmth=0.02, contrast=1.06,
        glows=[(0.72, 0.16, 0.85, "#EAF2FF", 0.65), (0.2, 0.9, 0.7, "#1B2733", 0.6)],
        bokeh=dict(count=12, strength=0.22, color="#DCEBFF")),

    # ---------- взрослые ----------
    "noch-u-okna": dict(
        top="#141A24", bot="#07080B", seed=31, vig=0.66, warmth=0.04, contrast=1.08,
        glows=[(0.78, 0.24, 0.42, "#F3CE9C", 0.95)],
        rects=[((0.62, 0.06, 0.95, 0.72), 0.02, "#F7D9AE", 0.26)],
        bokeh=dict(count=10, strength=0.24, color="#FFD9A6")),
    "novogodnij": dict(
        top="#1B2420", bot="#080B09", seed=37, vig=0.58, warmth=0.14,
        glows=[(0.3, 0.16, 0.62, "#FFD89C", 0.85), (0.8, 0.7, 0.5, "#2A4034", 0.5)],
        bokeh=dict(count=28, strength=0.42, color="#FFC978", area=0.95)),
    "yuvelirnyj": dict(
        top="#1B1714", bot="#070606", seed=41, vig=0.70, warmth=0.10, contrast=1.1,
        glows=[(0.50, 0.12, 0.50, "#FFE8BE", 1.0)],
        bokeh=dict(count=16, strength=0.34, color="#FFD48E")),
    "klassicheskij": dict(
        top="#27221C", bot="#090807", seed=43, vig=0.60, warmth=0.18,
        glows=[(0.62, 0.24, 0.55, "#F5D8AA", 0.85)],
        folds=dict(dir="v", freq=1.6, amount=0.10, color="#F6DCB4")),
    "papina-opora": dict(
        top="#1E2620", bot="#080A09", seed=47, vig=0.58, warmth=0.12, contrast=1.06,
        glows=[(0.78, 0.20, 0.70, "#F0D2A2", 0.75), (0.2, 0.8, 0.6, "#22302A", 0.55)],
        rects=[((0.68, 0.02, 0.98, 0.70), 0.02, "#F6DDBA", 0.28)]),
    "plechom-k-plechu": dict(
        top="#232730", bot="#08090B", seed=53, vig=0.62, warmth=0.06, contrast=1.05,
        glows=[(0.22, 0.18, 0.62, "#EBD6B6", 0.70), (0.9, 0.7, 0.5, "#3A3F4A", 0.45)],
        bokeh=dict(count=10, strength=0.24, color="#FFDDB0")),
}


def before_after():
    """«До» — ровный кадр с телефона дома, «после» — тёплая студия."""
    before = vgrad(W, H, "#4A463F", "#1E1C19", power=1.0)
    before = screen(before, radial((W, H), (0.30 * W, 0.05 * H), 1.05 * W, "#D9D4C8", 0.42))
    before = screen(before, soft_rect((W, H), (0.52 * W, 0.10 * H, 0.92 * W, 0.85 * H),
                                      0.03 * W, "#E4DFD2", 0.22))
    before = folds(before, 61, "v", 2.6, 0.16, "#CFC8BA")
    before = grade(before, "#D6D0C4", 0.04, 0.98)
    before = vignette(before, 0.34)
    before = grain(before, 5.5, 101)
    before.save(os.path.join(OUT, "do.webp"), "WEBP", quality=76, method=6)

    after = scene(SCENES["len-i-shtory"] | dict(seed=77, top="#302519", warmth=0.20))
    after.save(os.path.join(OUT, "posle.webp"), "WEBP", quality=86, method=6)


def sheet():
    files = sorted(f for f in os.listdir(OUT) if f.endswith(".webp") and not f.startswith("_"))
    cols, rows = 5, 3
    tw, th = 260, 325
    canvas = Image.new("RGB", (cols * tw, rows * th), (11, 11, 13))
    for i, f in enumerate(files[: cols * rows]):
        im = Image.open(os.path.join(OUT, f)).convert("RGB").resize((tw, th), Image.LANCZOS)
        canvas.paste(im, ((i % cols) * tw, (i // cols) * th))
    canvas.save(os.path.join(OUT, "_sheet.jpg"), "JPEG", quality=88)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, sp in SCENES.items():
        scene(sp).save(os.path.join(OUT, f"{name}.webp"), "WEBP", quality=84, method=6)
        print("ok", name)
    before_after()
    print("done")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", action="store_true")
    args = ap.parse_args()
    main()
    if args.sheet:
        sheet()
