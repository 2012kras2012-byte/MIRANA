# -*- coding: utf-8 -*-
"""Замена трёх лиц на одном кадре: по одному человеку за шаг.

Шаблон: mirana/faces/family.jpg (мама в центре, двое сыновей).
Лица: ref.jpg (мама), boy1.jpg (старший), boy2.jpg (младший).
Каждый шаг получает результат предыдущего и трогает ровно одного человека.
"""
from __future__ import annotations

import base64
import io
import json
import re
import sys
import time
import urllib.request
import uuid
from pathlib import Path

from PIL import Image

KIT = Path(r"C:\Users\oks\Documents\deepseek-harness\default-workspace\mirana")
KEY_FILE = Path(r"C:\Users\oks\Documents\deepseek-harness\default-workspace\mirana-landing\.secrets\ofox.key.md")
API = "https://api.ofox.ai/v1/images/edits"
MODEL = "openai/gpt-image-2.6-flare"
SIZE = "1024x1280"

BASE_PROMPT = (
    "High-quality, hyper-realistic face swap. Take the face and hair from the FIRST image and "
    "put it ONLY on {who} in the SECOND image. "
    "Leave every other person in the SECOND image completely untouched: same faces, same "
    "expressions, same hair. Do not add or remove people, do not change clothes, background, "
    "framing or lighting. "
    "The new face must look 100% natural, keep the skin texture, freckles and natural "
    "imperfections of the FIRST image, and follow the head tilt and gaze direction of the "
    "person in the SECOND image. No smoothing, no plastic look."
)

STEPS = [
    ("mom", "ref.jpg", "the adult woman in the center wearing the grey ribbed top"),
    ("boy1", "boy1.jpg", "the young man at the top wearing the black sweater"),
    ("boy2", "boy2.jpg", "the boy on the right wearing the white T-shirt"),
]


def read_key() -> str:
    text = KEY_FILE.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"sk-[A-Za-z0-9_\-]{16,}", text)
    if not m:
        sys.exit("нет ключа Ofox")
    return m.group(0)


def call(key: str, face: Path, template: Path, who: str) -> bytes:
    boundary = uuid.uuid4().hex
    prompt = BASE_PROMPT.format(who=who)
    parts = []
    for name, value in (("model", MODEL), ("prompt", prompt), ("n", "1"),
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
    sys.exit("нет картинки в ответе")


def main() -> int:
    out = KIT / "family3"
    out.mkdir(exist_ok=True)
    current = KIT / "faces" / "family.jpg"
    key = read_key()

    for i, (name, face_file, who) in enumerate(STEPS, 1):
        target = out / f"step{i}-{name}.webp"
        if target.exists():
            print(f"{name}: уже есть")
            current = target
            continue
        t0 = time.time()
        raw = call(key, KIT / "faces" / face_file, current, who)
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        img.save(target, "WEBP", quality=90, method=6)
        print(f"{name}: готово за {time.time() - t0:.0f} c")
        current = target

    # итоговое превью 4:5 для сайта + сравнение
    final = Image.open(current).convert("RGB")
    w, h = final.size
    target_ratio = 4 / 5
    if w / h > target_ratio:
        nw = int(round(h * target_ratio))
        left = (w - nw) // 2
        final = final.crop((left, 0, left + nw, h))
    final.resize((900, 1125), Image.LANCZOS).save(out / "family-final.webp", "WEBP", quality=86, method=6)

    before = Image.open(KIT / "faces" / "family.jpg").convert("RGB")
    bw, bh = before.size
    if bw / bh > target_ratio:
        nw = int(round(bh * target_ratio))
        before = before.crop(((bw - nw) // 2, 0, (bw - nw) // 2 + nw, bh))
    before = before.resize((900, 1125), Image.LANCZOS)
    pair = Image.new("RGB", (900 * 2 + 16, 1125), (11, 11, 13))
    pair.paste(before, (0, 0))
    pair.paste(Image.open(out / "family-final.webp"), (916, 0))
    pair.save(out / "family-pair.png")
    print("готово")
    return 0


if __name__ == "__main__":
    sys.exit(main())
