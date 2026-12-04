# -*- coding: utf-8 -*-
"""
Генерация фотографий для лендинга MIRANA через Ofox (OpenAI-совместимый API).

Один образ = один вызов API. Повторных попыток и «перегенераций на всякий
случай» нет: если кадр не устроил, его переделывают отдельной командой --only.

Команды:
    python scripts/ofox_gen.py --check             # ключ и список моделей (0 токенов)
    python scripts/ofox_gen.py --list              # что уже сгенерировано
    python scripts/ofox_gen.py --dry-run           # план без вызовов API
    python scripts/ofox_gen.py --yes               # сгенерировать всё недостающее
    python scripts/ofox_gen.py --only do --yes     # один образ
    python scripts/ofox_gen.py --sheet             # контактный лист для проверки

Ключ берётся из (по порядку): --key, переменная окружения OFOX_API_KEY,
файл .secrets/ofox.key, файл ~/.ofox/key.

Результат: img/_raw/<имя>.png (оригинал) + запись в журнал img/_raw/_calls.jsonl.
В сайт картинки попадают только после проверки — через scripts/promote.py.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "photo-prompts.json"
RAW_DIR = ROOT / "img" / "_raw"
REVIEW_DIR = ROOT / "img" / "_review"
CALLS_LOG = RAW_DIR / "_calls.jsonl"
COUNTER = RAW_DIR / "_calls.json"

API_BASE = "https://api.ofox.ai/v1"
PROVIDER_HEADER = ("X-OfoxAI-Provider-Type", "openai")
TIMEOUT = 600


# --------------------------------------------------------------------------- #
# ключ
# --------------------------------------------------------------------------- #
TOKEN_RE = re.compile(r"(sk-[A-Za-z0-9_\-]{16,})")
ENV_RE = re.compile(r"OFOX_API_KEY\s*[=:]\s*[\"']?([A-Za-z0-9_\-\.]{16,})")


def _extract_token(text: str) -> str | None:
    """Достаёт ключ из чего угодно: README, .env, «sk-...», строка с кавычками."""
    for rx in (TOKEN_RE, ENV_RE):
        found = rx.search(text)
        if found:
            return found.group(1)
    # последний шанс: одинокая ASCII-строка без пробелов
    for line in text.splitlines():
        value = line.strip().strip('"').strip("'")
        if (len(value) >= 20 and value.isascii()
                and not any(ch.isspace() for ch in value)
                and not value.startswith("#")):
            return value
    return None


def _read_key_file(path: Path) -> str | None:
    """Читает ключ из файла: ищет sk-…, не зависит от обёртки и лишних строк."""
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None
    if not text.strip():
        return None
    return _extract_token(text)


def _key_candidates() -> list[Path]:
    """Все места, где может лежать ключ (включая ofox.key.txt от Блокнота)."""
    secrets = ROOT / ".secrets"
    found: list[Path] = [secrets / "ofox.key", secrets / "ofox.key.txt"]
    if secrets.is_dir():
        for path in sorted(secrets.iterdir()):
            if path.is_file() and path.name.lower().startswith("ofox") and path.name != "ofox.key.txt":
                found.append(path)
    found.append(Path.home() / ".ofox" / "key")
    return found


def find_key(cli_key: str | None) -> str | None:
    if cli_key:
        return cli_key.strip()
    env = os.getenv("OFOX_API_KEY", "").strip()
    if env:
        return env
    for path in _key_candidates():
        value = _read_key_file(path)
        if value:
            return value
    return None


def key_source(cli_key: str | None) -> str:
    if cli_key:
        return "--key"
    if os.getenv("OFOX_API_KEY", "").strip():
        return "переменная окружения OFOX_API_KEY"
    for path in _key_candidates():
        if _read_key_file(path):
            return f"файл {path}"
    return "не найден"


def key_files_state() -> list[str]:
    """Что нашлось в .secrets — помогает объяснить, почему ключа нет."""
    out: list[str] = []
    for path in _key_candidates():
        if path.exists():
            size = path.stat().st_size
            state = "пустой" if size == 0 else f"{size} байт"
            out.append(f"{path} — {state}")
    return out


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
def _request(url: str, data: bytes, headers: dict[str, str]) -> dict:
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"HTTP {exc.code}: {detail[:600]}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"сеть: {exc.reason}") from None
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        raise RuntimeError(f"ответ не JSON: {body[:400]}") from None


def api_generate(key: str, model: str, prompt: str, size: str, quality: str) -> dict:
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "n": 1,
        "size": size,
        "quality": quality,
    }).encode("utf-8")
    return _request(f"{API_BASE}/images/generations", payload, {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        PROVIDER_HEADER[0]: PROVIDER_HEADER[1],
    })


def api_edit(key: str, model: str, prompt: str, size: str, quality: str,
             image_path: Path) -> dict:
    boundary = uuid.uuid4().hex
    parts: list[bytes] = []

    for name, value in (("model", model), ("prompt", prompt), ("n", "1"),
                        ("size", size), ("quality", quality)):
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n"
            f"{value}\r\n".encode("utf-8")
        )

    image_bytes = image_path.read_bytes()
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; "
        f"filename=\"{image_path.name}\"\r\nContent-Type: image/png\r\n\r\n".encode("utf-8")
    )
    parts.append(image_bytes)
    parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))

    return _request(f"{API_BASE}/images/edits", b"".join(parts), {
        "Authorization": f"Bearer {key}",
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        PROVIDER_HEADER[0]: PROVIDER_HEADER[1],
    })


def api_models(key: str) -> list[str]:
    req = urllib.request.Request(f"{API_BASE}/models", headers={
        "Authorization": f"Bearer {key}",
    })
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8", "replace"))
    return [m.get("id", "") for m in data.get("data", [])]


# --------------------------------------------------------------------------- #
# ответ → картинка
# --------------------------------------------------------------------------- #
def save_image(response: dict, target: Path) -> tuple[int, str]:
    items = response.get("data") or []
    if not items:
        raise RuntimeError(f"в ответе нет data: {str(response)[:400]}")
    item = items[0]

    b64 = item.get("b64_json")
    if b64:
        raw = base64.b64decode(b64)
        target.write_bytes(raw)
        return len(raw), "b64_json"

    url = item.get("url")
    if url:
        with urllib.request.urlopen(url, timeout=120) as resp:
            raw = resp.read()
        target.write_bytes(raw)
        return len(raw), "url"

    raise RuntimeError(f"нет ни b64_json, ни url: {str(item)[:300]}")


# --------------------------------------------------------------------------- #
# журнал и бюджет
# --------------------------------------------------------------------------- #
def read_counter() -> int:
    if COUNTER.exists():
        try:
            return int(json.loads(COUNTER.read_text(encoding="utf-8")).get("count", 0))
        except Exception:  # noqa: BLE001
            return 0
    return 0


def bump_counter(n: int = 1) -> int:
    total = read_counter() + n
    COUNTER.write_text(json.dumps({"count": total}), encoding="utf-8")
    return total


def log_call(entry: dict) -> None:
    with CALLS_LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


# --------------------------------------------------------------------------- #
# манифест
# --------------------------------------------------------------------------- #
def load_manifest(path: str | None = None) -> dict:
    manifest = Path(path) if path else MANIFEST
    if not manifest.is_absolute():
        manifest = ROOT / manifest
    if not manifest.exists():
        raise SystemExit(f"Нет манифеста {manifest}")
    return json.loads(manifest.read_text(encoding="utf-8"))


def raw_path(name: str) -> Path:
    return RAW_DIR / f"{name}.png"


def select(items: list[dict], only: list[str] | None, force: bool) -> list[dict]:
    if only:
        wanted = {n.strip() for n in only}
        unknown = wanted - {i["name"] for i in items}
        if unknown:
            raise SystemExit(f"Нет таких образов: {', '.join(sorted(unknown))}")
        items = [i for i in items if i["name"] in wanted]
    else:
        items = [i for i in items if force or not raw_path(i["name"]).exists()]
    return items


def print_plan(items: list[dict], model: str, size: str, quality: str) -> None:
    print(f"\nМодель:   {model}")
    print(f"Размер:   {size} (4:5)")
    print(f"Качество: {quality}")
    print(f"Вызовов:  {len(items)}\n")
    for i, item in enumerate(items, 1):
        mode = "generate" if item.get("mode", "generate") == "generate" else f"edit ← {item.get('source')}"
        print(f"  {i:2}. {item['name']:<20} {mode:<22} {item.get('title', '')}")
    print()


# --------------------------------------------------------------------------- #
# команды
# --------------------------------------------------------------------------- #
def print_no_key_hint() -> None:
    print("Ключ не найден.\n")
    state = key_files_state()
    if state:
        print("Что лежит в .secrets:")
        for line in state:
            print(f"  · {line}")
        print()
    print("Вставьте ключ в файл .secrets/ofox.key и сохраните (Ctrl+S):")
    print(f"  {ROOT / '.secrets' / 'ofox.key'}")
    print("Подойдёт и ofox.key.txt из Блокнота, и переменная OFOX_API_KEY, и --key.")


def cmd_check(key: str | None, cfg: dict) -> int:
    if not key:
        print_no_key_hint()
        return 2
    print(f"Ключ: {key_source(None)}")
    print(f"Ключ: ...{key[-6:]} (длина {len(key)})")
    try:
        models = api_models(key)
    except Exception as exc:  # noqa: BLE001
        print(f"Модели получить не удалось: {exc}")
        return 1
    print(f"Доступно моделей: {len(models)}")
    wanted = cfg.get("model")
    print(f"Наша модель {wanted}: {'есть' if wanted in models else 'НЕ найдена в списке'}")
    print("\nПримеры моделей:")
    for m in models[:25]:
        print("  ·", m)
    return 0


def cmd_list(cfg: dict) -> int:
    print(f"\n{'образ':<22} {'оригинал':<10} {'на сайте':<10} название")
    print("-" * 70)
    for item in cfg["items"]:
        raw = "есть" if raw_path(item["name"]).exists() else "—"
        site_file = ROOT / item["file"]
        site = "есть" if site_file.exists() else "—"
        print(f"{item['name']:<22} {raw:<10} {site:<10} {item.get('title', '')}")
    print(f"\nВызовов API сделано всего: {read_counter()}")
    return 0


def cmd_sheet(cfg: dict) -> int:
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for item in cfg["items"]:
        p = raw_path(item["name"])
        if not p.exists():
            continue
        rows.append(
            f'<figure><img src="../_raw/{p.name}" alt="{item["name"]}">'
            f'<figcaption><b>{item["name"]}</b><br>{item.get("title", "")}</figcaption></figure>'
        )
    html = f"""<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8">
<title>MIRANA · проверка кадров</title>
<style>
body{{margin:0;background:#0B0B0D;color:#F3EFE7;font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;padding:28px}}
h1{{font-size:20px;font-weight:600;margin:0 0 6px}}
p.meta{{color:#8A8272;margin:0 0 24px;font-size:12px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}}
figure{{margin:0;background:#121216;border:1px solid rgba(255,255,255,.08);border-radius:14px;overflow:hidden}}
img{{width:100%;display:block;aspect-ratio:4/5;object-fit:cover;background:#0E0E11}}
figcaption{{padding:10px 12px;font-size:12px;color:#B8B1A3}}
b{{color:#E9D3A0;font-weight:600}}
</style></head><body>
<h1>Кадры после генерации</h1>
<p class="meta">Всего: {len(rows)} · проверьте глазами и назовите те, что идут на сайт</p>
<div class="grid">{''.join(rows)}</div>
</body></html>"""
    out = REVIEW_DIR / "sheet.html"
    out.write_text(html, encoding="utf-8")
    print(f"Контактный лист: {out}")
    print(f"Открыть: start \"\" \"{out}\"")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Генерация фото MIRANA через Ofox")
    parser.add_argument("--check", action="store_true", help="проверить ключ и модели")
    parser.add_argument("--list", action="store_true", help="что уже сгенерировано")
    parser.add_argument("--sheet", action="store_true", help="контактный лист")
    parser.add_argument("--dry-run", action="store_true", help="показать план без вызовов")
    parser.add_argument("--only", nargs="+", metavar="NAME", help="только эти образы")
    parser.add_argument("--force", action="store_true", help="перегенерировать существующие")
    parser.add_argument("--yes", action="store_true", help="подтвердить платные вызовы")
    parser.add_argument("--max-total", type=int, default=40, help="предел вызовов всего")
    parser.add_argument("--key", help="ключ (лучше через .secrets/ofox.key)")
    parser.add_argument("--model", help="переопределить модель из манифеста")
    parser.add_argument("--size", help="переопределить размер")
    parser.add_argument("--quality", help="переопределить качество")
    parser.add_argument("--manifest", help="другой манифест (по умолчанию photo-prompts.json)")
    args = parser.parse_args()

    cfg = load_manifest(args.manifest)
    model = args.model or cfg.get("model")
    size = args.size or cfg.get("size")
    quality = args.quality or cfg.get("quality")

    if args.check:
        return cmd_check(find_key(args.key), cfg)

    if args.list:
        return cmd_list(cfg)

    if args.sheet:
        return cmd_sheet(cfg)

    key = find_key(args.key)
    items = select(cfg["items"], args.only, args.force)
    planned = len(items)

    print_plan(items, model, size, quality)

    if args.dry_run:
        print("Режим --dry-run: вызовов не будет.")
        return 0

    if planned == 0:
        print("Нечего делать: все кадры уже есть. Перегенерировать — --force или --only.")
        return 0

    if not key:
        print_no_key_hint()
        return 2

    total_before = read_counter()
    if total_before + planned > args.max_total and not args.force:
        print(f"Стоп: это {planned} вызов(ов) сверх предела {args.max_total} "
              f"(сделано {total_before}). Нужен --max-total больше или --force.")
        return 3

    if not args.yes:
        print(f"Это {planned} платн(ых/ый) вызов(а/ов). Добавьте --yes, чтобы запустить.")
        return 4

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    ok, failed = 0, []

    for idx, item in enumerate(items, 1):
        name = item["name"]
        target = raw_path(name)
        mode = item.get("mode", "generate")
        started = time.time()
        print(f"[{idx}/{planned}] {name} … ", end="", flush=True)

        try:
            if mode == "edit":
                src = raw_path(item.get("source", ""))
                if not src.exists():
                    raise RuntimeError(f"нет исходника {src.name} — сначала сгенерируйте {item.get('source')}")
                response = api_edit(key, model, item["prompt"], size, quality, src)
            else:
                response = api_generate(key, model, item["prompt"], size, quality)

            size_bytes, kind = save_image(response, target)
            ms = int((time.time() - started) * 1000)
            bump_counter(1)
            log_call({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "name": name,
                      "model": model, "size": size, "quality": quality,
                      "mode": mode, "ms": ms, "bytes": size_bytes, "source": kind})
            print(f"готово · {size_bytes // 1024} КБ · {ms / 1000:.0f} с")
            ok += 1
        except Exception as exc:  # noqa: BLE001
            ms = int((time.time() - started) * 1000)
            bump_counter(1)
            log_call({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "name": name,
                      "model": model, "mode": mode, "ms": ms, "error": str(exc)[:500]})
            print(f"ОШИБКА · {str(exc)[:200]}")
            failed.append(name)

    print(f"\nГотово: {ok} · ошибок: {len(failed)}")
    if failed:
        print("Не удались: " + ", ".join(failed))
        print("Повторить штучно: python scripts/ofox_gen.py --only " + " ".join(failed) + " --yes")
    print(f"Всего вызовов API за всё время: {read_counter()}")
    print("Посмотреть кадры: python scripts/ofox_gen.py --sheet")
    return 0 if not failed else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(main())
