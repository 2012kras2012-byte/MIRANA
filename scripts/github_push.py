# -*- coding: utf-8 -*-
"""
Публикация сайта MIRANA на GitHub Pages.

Работает без установленного git: файлы отправляются через GitHub API одним
коммитом. Если git на машине есть — можно попросить классический путь (--git).

    python scripts/github_push.py --check          # проверить токен и репозиторий
    python scripts/github_push.py --dry-run        # показать, что изменится
    python scripts/github_push.py "обновил цены"   # опубликовать
    python scripts/github_push.py "..." --pages    # ещё и включить Pages

Токен: .secrets/github.token (одна строка, ghp_… или github_pat_…).
Репозиторий: .secrets/github.repo в виде owner/repo (или --repo).
Токен нигде не сохраняется: он живёт только в памяти процесса.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRETS = ROOT / ".secrets"
TOKEN_FILE = SECRETS / "github.token"
REPO_FILE = SECRETS / "github.repo"
API = "https://api.github.com"

SKIP_DIRS = {"_raw", "_review", "__pycache__", ".secrets", ".git", "inbox", "out"}
SKIP_PREFIXES = (".chrome",)
SKIP_SUFFIXES = {".pyc"}


# --------------------------------------------------------------------------- #
# входные данные и файлы
# --------------------------------------------------------------------------- #
def read_secret(path: Path) -> str | None:
    if not path.exists():
        return None
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.strip().strip('"').strip("'")
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            line = line.split("=", 1)[1].strip()
        return line
    return None


def find_secret(stem: str) -> str | None:
    """Ищет файл секрета: .secrets/<stem> или .secrets/<stem>.txt/.md (Блокнот)."""
    candidates = [SECRETS / stem]
    if SECRETS.is_dir():
        candidates += sorted(p for p in SECRETS.iterdir()
                             if p.is_file() and p.name.lower().startswith(stem.lower() + "."))
    for path in candidates:
        value = read_secret(path)
        if value:
            return value
    return None


def resolve_repo(cli: str | None) -> str | None:
    value = cli or os.getenv("GITHUB_REPO") or find_secret("github.repo")
    if not value:
        return None
    value = value.strip().removeprefix("https://github.com/").removesuffix(".git").strip("/")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", value):
        print(f"× Имя репозитория должно быть вида owner/repo, получено: {value}")
        return None
    return value


def resolve_token(cli: str | None) -> str | None:
    value = cli or os.getenv("GITHUB_TOKEN") or find_secret("github.token")
    if not value:
        return None
    # бывает, что токен копируют из отрендеренного Markdown: github\_pat\_…
    return value.replace("\\", "").replace("`", "").strip().strip('"').strip("'")


def collect_files() -> list[tuple[str, Path]]:
    """Файлы, которые должны попасть в репозиторий (та же логика, что в .gitignore)."""
    items: list[tuple[str, Path]] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS or part.startswith(SKIP_PREFIXES) or part.startswith("_")
               for part in rel.parts):
            continue
        if path.suffix in SKIP_SUFFIXES:
            continue
        if path.name.startswith("_") and path.suffix.lower() in {".png", ".html", ".jpg"}:
            continue
        items.append((rel.as_posix(), path))
    return items


def blob_sha(data: bytes) -> str:
    """SHA Git-блоба — считается локально, без git."""
    header = f"blob {len(data)}\0".encode()
    return hashlib.sha1(header + data).hexdigest()


# --------------------------------------------------------------------------- #
# API
# --------------------------------------------------------------------------- #
def api(method: str, path: str, token: str, payload: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        f"{API}{path}", data=data, method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "mirana-deploy",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode("utf-8", "replace")
            return resp.status, (json.loads(body) if body.strip() else {})
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        try:
            return exc.code, (json.loads(body) if body.strip() else {})
        except json.JSONDecodeError:
            return exc.code, {"message": body[:300]}
    except urllib.error.URLError as exc:
        return 0, {"message": f"сеть недоступна: {exc.reason}"}


def remote_tree(token: str, repo: str, branch: str) -> tuple[dict[str, str], str | None, str | None]:
    """Возвращает (path → blob sha, sha коммита, sha дерева). Пустой репозиторий — ({}, None, None)."""
    status, ref = api("GET", f"/repos/{repo}/git/ref/heads/{branch}", token)
    if status == 404:
        return {}, None, None
    if status != 200:
        print(f"× Не удалось прочитать ветку {branch} ({status}): {ref.get('message')}")
        return {}, None, None

    commit_sha = ref.get("object", {}).get("sha")
    status, commit = api("GET", f"/repos/{repo}/git/commits/{commit_sha}", token)
    if status != 200:
        return {}, None, None
    tree_sha = commit.get("tree", {}).get("sha")

    files: dict[str, str] = {}
    status, tree = api("GET", f"/repos/{repo}/git/trees/{tree_sha}?recursive=1", token)
    if status == 200:
        for node in tree.get("tree", []):
            if node.get("type") == "blob":
                files[node["path"]] = node["sha"]
    return files, commit_sha, tree_sha


# --------------------------------------------------------------------------- #
# команды
# --------------------------------------------------------------------------- #
def cmd_check(token: str | None, repo: str | None) -> int:
    if not token:
        print("× Нет токена: положите его в .secrets/github.token")
        return 1

    status, user = api("GET", "/user", token)
    if status != 200:
        print(f"× Токен не принят ({status}): {user.get('message')}")
        return 1
    print(f"✓ Токен принят: аккаунт {user.get('login')}")

    if not repo:
        print("× Не указан репозиторий: .secrets/github.repo (owner/repo) или --repo")
        return 1

    if token:
        status, data = api("GET", f"/repos/{repo}", token)
        if status != 200:
            print(f"× Репозиторий недоступен ({status}): {data.get('message')}")
            print("  Проверьте, что репозиторий создан и токену дали доступ к нему.")
            return 1
        print(f"✓ Репозиторий найден: {repo} (ветка: {data.get('default_branch')})")

        status_pages, pages = api("GET", f"/repos/{repo}/pages", token)
        if status_pages == 200:
            print(f"✓ Pages включены: {pages.get('html_url')}")
        elif status_pages == 404:
            print("· Pages ещё не включены — включает команда с флагом --pages")
        else:
            print(f"· Статус Pages: HTTP {status_pages} ({pages.get('message')})")

        files = collect_files()
        print(f"· В папке {len(files)} файлов к публикации")

    print("\nИтого: можно публиковать")
    return 0


def cmd_publish(token: str | None, repo: str | None, message: str,
                dry_run: bool, enable_pages: bool, delete: list[str] | None = None) -> int:
    delete = delete or []
    if not repo:
        print("× Не указан репозиторий (.secrets/github.repo или --repo owner/repo)")
        return 2
    if not token and not dry_run:
        print("× Нет токена (.secrets/github.token)")
        return 2

    files = collect_files()
    if not files:
        print("× Нет файлов для публикации")
        return 1

    branch = "main"
    declared = None
    if token:
        status, info = api("GET", f"/repos/{repo}", token)
        if status != 200:
            print(f"× Репозиторий недоступен ({status}): {info.get('message')}")
            return 1
        declared = info.get("default_branch") or "main"
        branch = declared

    remote: dict[str, str] = {}
    base_commit = base_tree = None
    if token:
        remote, base_commit, base_tree = remote_tree(token, repo, branch)
    else:
        print("· --dry-run без токена: сравнение с GitHub пропущено, покажу все файлы")

    changed: list[tuple[str, Path, bytes]] = []
    same = 0
    for rel, path in files:
        data = path.read_bytes()
        if remote.get(rel) == blob_sha(data):
            same += 1
            continue
        changed.append((rel, path, data))

    print(f"\nРепозиторий: {repo} · ветка {branch}")
    print(f"Файлов всего: {len(files)} · без изменений: {same} · к отправке: {len(changed)}")
    for rel, _, data in changed[:25]:
        print(f"  + {rel} ({len(data) // 1024} КБ)")
    if len(changed) > 25:
        print(f"  … и ещё {len(changed) - 25}")

    if not changed and not delete:
        print("\nВсё уже опубликовано — изменений нет.")
        if token:
            return ensure_pages(token, repo, branch)
        return 0

    if dry_run:
        for rel in delete:
            print(f"  − удалить {rel}")
        print("\n--dry-run: ничего не отправлено.")
        return 0

    # 1. блобы
    tree_nodes = []
    for rel, _, data in changed:
        status, blob = api("POST", f"/repos/{repo}/git/blobs", token, {
            "content": base64.b64encode(data).decode("ascii"),
            "encoding": "base64",
        })
        if status not in (200, 201):
            print(f"× Блоб {rel} не создан ({status}): {blob.get('message')}")
            return 1
        tree_nodes.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        print(f"  → {rel}")

    for rel in delete:
        tree_nodes.append({"path": rel, "mode": "100644", "type": "blob", "sha": None})
        print(f"  − {rel}")

    # 2. дерево
    tree_payload: dict = {"tree": tree_nodes}
    if base_tree:
        tree_payload["base_tree"] = base_tree
    status, tree = api("POST", f"/repos/{repo}/git/trees", token, tree_payload)
    if status not in (200, 201):
        print(f"× Дерево не создано ({status}): {tree.get('message')}")
        return 1

    # 3. коммит
    commit_payload = {"message": message, "tree": tree["sha"], "parents": [base_commit] if base_commit else []}
    status, commit = api("POST", f"/repos/{repo}/git/commits", token, commit_payload)
    if status not in (200, 201):
        print(f"× Коммит не создан ({status}): {commit.get('message')}")
        return 1

    # 4. сдвигаем ветку
    if base_commit:
        status, ref = api("PATCH", f"/repos/{repo}/git/refs/heads/{branch}", token,
                          {"sha": commit["sha"], "force": False})
    else:
        status, ref = api("POST", f"/repos/{repo}/git/refs", token,
                          {"ref": f"refs/heads/{branch}", "sha": commit["sha"]})
    if status not in (200, 201):
        print(f"× Ветка не обновлена ({status}): {ref.get('message')}")
        return 1

    owner, name = repo.split("/")
    print(f"\n✓ Опубликовано: {len(changed)} файл(ов), коммит {commit['sha'][:7]}")
    print(f"  https://github.com/{repo}/commit/{commit['sha']}")

    if enable_pages or True:
        ensure_pages(token, repo, branch, quiet=not enable_pages)
    print(f"\nСайт: https://{owner}.github.io/{name}/")
    print("Если Pages включились только что — первая сборка 1–5 минут (вкладка Actions).")
    return 0


def ensure_pages(token: str, repo: str, branch: str, quiet: bool = False) -> int:
    owner, name = repo.split("/")
    url = f"https://{owner}.github.io/{name}/"
    status, pages = api("GET", f"/repos/{repo}/pages", token)
    if status == 200:
        if not quiet:
            print(f"\n✓ Pages уже включены: {pages.get('html_url') or url}")
        return 0

    status, data = api("POST", f"/repos/{repo}/pages", token,
                       {"source": {"branch": branch, "path": "/"}})
    if status in (201, 204):
        print(f"\n✓ Pages включены: {url}")
        return 0
    if status == 409:
        print(f"\n· Pages уже включены: {url}")
        return 0
    print(f"\n· Pages не включились автоматически ({status}): {data.get('message')}")
    print("  Включите руками: Settings → Pages → Deploy from a branch → main → / (root)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Публикация лендинга MIRANA на GitHub Pages")
    parser.add_argument("message", nargs="?", default="обновление сайта", help="сообщение коммита")
    parser.add_argument("--check", action="store_true", help="проверить токен и репозиторий")
    parser.add_argument("--dry-run", action="store_true", help="без отправки")
    parser.add_argument("--pages", action="store_true", help="включить Pages через API")
    parser.add_argument("--repo", help="owner/repo")
    parser.add_argument("--token", help="токен (лучше файлом)")
    parser.add_argument("--delete", nargs="*", default=[],
                        help="пути файлов, которые удалить из репозитория")
    args = parser.parse_args()

    token = resolve_token(args.token)
    repo = resolve_repo(args.repo)

    if args.check:
        return cmd_check(token, repo)
    return cmd_publish(token, repo, args.message, args.dry_run, args.pages, args.delete)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(main())
