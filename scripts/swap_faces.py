# -*- coding: utf-8 -*-
"""Face swap по шаблонам каталога: первое фото — лицо, второе — шаблон.

    python scripts/swap_faces.py --ref mirana/faces/ref.jpg --out mirana/swaps --only t01
    python scripts/swap_faces.py --ref ... --out ... --all

Промт и способ отправки двух картинок повторяют face-swap-bot/main.py.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys
import time
import urllib.request
import uuid
from pathlib import Path

from PIL import Image

BASE = Path(__file__).resolve().parent.parent
KEY_FILE = Path(r"C:\Users\oks\Documents\deepseek-harness\default-workspace\mirana-landing\.secrets\ofox.key.md")
API = "https://api.ofox.ai/v1/images/edits"
MODEL = "openai/gpt-image-2.6-flare"
SIZE = "1024x1280"

PROMPT = (
    "High-quality, hyper-realistic face swap. Take the face and hair from the FIRST image and "
    "put it on the adult woman in the SECOND image. Keep every other person — man, children, "
    "baby — and all animals, objects and background in the SECOND image completely unchanged. "
    "CRITICAL RULE 1 (Realism): the resulting face must look 100% natural and alive. Preserve "
    "skin texture, pores, fine lines and natural imperfections from the first photo. Do NOT "
    "smooth the skin, do NOT make it look plastic or like a doll. Keep the natural lighting and "
    "shadows of the SECOND image. "
    "CRITICAL RULE 2 (Pose): replicate exactly the head tilt, neck rotation and gaze direction "
    "of the woman in the SECOND image. "
    "CRITICAL RULE 3 (Identity): the woman must be highly recognizable and look exactly like the "
    "FIRST photo. Do not change her hair length. "
    "Do not add or remove people. Do not change the framing."
)


def read_key() -> str:
    text = KEY_FILE.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"sk-[A-Za-z0-9_\-]{16,}", text)
    if not m:
        sys.exit("не нашёл ключ Ofox")
    return m.group(0)


def call(key: str, face: Path, template: Path) -> bytes:
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in (("model", MODEL), ("prompt", PROMPT), ("n", "1"),
                        ("size", SIZE), ("quality", "high")):
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n"
            f"{value}\r\n".encode()
        )
    for fname, path in (("user_face.jpg", face), ("template.jpg", template)):
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; "
            f"filename=\"{fname}\"\r\nContent-Type: image/jpeg\r\n\r\n".encode()
        )
        parts.append(path.read_bytes())
        parts.append(b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())

    req = urllib.request.Request(API, data=b"".join(parts), method="POST")
    req.add_header("Authorization", "Bearer " + key)
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("X-OfoxAI-Provider-Type", "openai")
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read().decode())
    item = (data.get("data") or [{}])[0]
    if item.get("b64_json"):
        return base64.b64decode(item["b64_json"])
    if item.get("url"):
        with urllib.request.urlopen(item["url"], timeout=300) as r:
            return r.read()
    sys.exit(f"нет картинки в ответе: {str(data)[:300]}")


def crop_45(img: Image.Image) -> Image.Image:
    w, h = img.size
    target = 4 / 5
    if w / h > target:
        nw = int(round(h * target))
        left = (w - nw) // 2
        img = img.crop((left, 0, left + nw, h))
    elif w / h < target:
        nh = int(round(w / target))
        top = max(0, int(round((h - nh) * 0.3)))
        img = img.crop((0, top, w, top + nh))
    return img


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--src", default=str(Path(r"C:\Users\oks\Documents\deepseek-harness\default-workspace\mirana\faces")))
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()

    ref = Path(args.ref)
    out = Path(args.out)
    (out / "raw").mkdir(parents=True, exist_ok=True)
    (out / "final").mkdir(parents=True, exist_ok=True)
    (out / "sm").mkdir(parents=True, exist_ok=True)

    names = sorted(p.stem for p in Path(args.src).glob("t*.jpg"))
    if args.only:
        names = [n for n in names if n in args.only.split(",")]
    if not args.all and not args.only:
        sys.exit("укажите --only t01 или --all")

    key = read_key()
    done, failed = [], []
    for name in names:
        if (out / "final" / f"{name}.webp").exists():
            print(f"{name}: уже есть, пропуск")
            continue
        src = Path(args.src) / f"{name}.jpg"
        t0 = time.time()
        try:
            raw = call(key, ref, src)
        except Exception as exc:  # noqa: BLE001
            print(f"{name}: ОШИБКА {type(exc).__name__}: {exc}")
            failed.append(name)
            continue
        (out / "raw" / f"{name}.png").write_bytes(raw)
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        img = crop_45(img)
        img.resize((900, 1125), Image.LANCZOS).save(out / "final" / f"{name}.webp", "WEBP", quality=86, method=6)
        img.resize((450, 563), Image.LANCZOS).save(out / "sm" / f"{name}.webp", "WEBP", quality=80, method=6)
        print(f"{name}: готово за {time.time() - t0:.0f} c")
        done.append(name)

    print(f"\nитого: готово {len(done)}, ошибок {len(failed)} {failed}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
