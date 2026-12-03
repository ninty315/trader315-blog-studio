#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Trader315 Blog Studio — 자동 업데이트 (auto_update.py)
=====================================================

깃허브 공개 저장소(`ninty315/trader315-blog-studio`)의 `main` 브랜치에 새 버전이
올라와 있으면, **코드 파일만** 내려받아 지금 폴더에 덮어씁니다.

- 파이썬 3.9+ 표준 라이브러리만 씁니다. (외부 패키지 0개 — urllib · zipfile · shutil · pathlib)
- 시작할 때 `VERSION` 을 4초 안에 조회하고, 원격 버전이 더 높을 때만 받습니다.
- 네트워크 오류·타임아웃·깃허브 장애 때는 **오류를 내지 않고 경고 한 줄만** 출력한 뒤
  기존 버전 그대로 실행됩니다. (스튜디오 실행을 절대 막지 않습니다)

절대 건드리지 않는 것
    `.env`  ·  `data/`(원고·학습 글·API 키·사용량)  ·  `~/.trader315`(자동 백업 폴더)  ·  `.git/`

받아 오는 것
    `blog_studio.py` · `auto_update.py` · `VERSION` · `README.md` · `.env.example`
    `web/` · `tests/` · `start_blog_studio.bat` · `Trader315_블로그_스튜디오.bat` · `build_zip.py`

사용
    python auto_update.py            # 확인 → 새 버전이면 내려받아 덮어쓰기
    python auto_update.py --check    # 확인만 (내려받지 않음)
    python auto_update.py --force    # 같은 버전이어도 다시 받기 (복구용)
    python auto_update.py --quiet    # "최신입니다" 안내를 숨김

환경 변수
    BLOG_STUDIO_NO_AUTO_UPDATE=1     # 자동 업데이트를 끔 (테스트·오프라인용)
    BLOG_STUDIO_UPDATE_TIMEOUT=4     # 조회 타임아웃(초)
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

APP_NAME = "Trader315 Blog Studio"
GITHUB_OWNER = "ninty315"
GITHUB_REPO = "trader315-blog-studio"
GITHUB_BRANCH = "main"

VERSION_URL = "https://raw.githubusercontent.com/%s/%s/%s/VERSION" % (
    GITHUB_OWNER, GITHUB_REPO, GITHUB_BRANCH)
ARCHIVE_URL = "https://github.com/%s/%s/archive/refs/heads/%s.zip" % (
    GITHUB_OWNER, GITHUB_REPO, GITHUB_BRANCH)

DEFAULT_TIMEOUT = 4.0
USER_AGENT = "Trader315-BlogStudio-AutoUpdate"

BASE_DIR = Path(__file__).resolve().parent

# 덮어쓸 코드 파일 (이 목록에 없는 파일은 zip 에 있어도 건드리지 않는다)
CODE_FILES = (
    "blog_studio.py",
    "auto_update.py",
    "VERSION",
    "README.md",
    ".env.example",
    "start_blog_studio.bat",
    "Trader315_블로그_스튜디오.bat",
    "build_zip.py",
)
# 통째로 맞출 코드 폴더 (web/·tests/ 안만)
CODE_DIRS = ("web", "tests")

# 어떤 경우에도 지우거나 덮어쓰지 않는 이름
PROTECTED_NAMES = {
    ".env", ".git", ".gitignore", "data", ".trader315", "__pycache__",
    "config.json", "usage.json", "links_sync.json", "hot_issues.json",
    "macro_news.json", "link_map.json", "drafts", "photos", "styles",
}
CODE_SUFFIXES = {".py", ".js", ".css", ".html", ".json", ".md", ".bat", ".cmd", ".txt", ".example"}

TAG = "[자동 업데이트]"


class UpdateError(Exception):
    """업데이트를 진행할 수 없을 때 (메시지는 사용자에게 한 줄로 보여 준다)."""


# ---------------------------------------------------------------------------
# 버전 비교
# ---------------------------------------------------------------------------

def parse_version(text):
    """'1.0.23' · 'v1.0.23' · '1.0.23-beta' → (1, 0, 23). 읽을 수 없으면 (0, 0, 0)."""
    parts = []
    raw = str(text or "").strip().lstrip("vV")
    for chunk in raw.replace("-", ".").replace("_", ".").split("."):
        digits = ""
        for ch in chunk:
            if ch.isdigit():
                digits += ch
            else:
                break
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:4])


def is_newer(remote, local):
    """원격 버전이 로컬보다 높은가."""
    return parse_version(remote) > parse_version(local)


def local_version(base_dir=None):
    """지금 폴더의 버전. VERSION 파일이 없으면 blog_studio.py 의 VERSION 을 읽는다."""
    base = Path(base_dir or BASE_DIR)
    path = base / "VERSION"
    try:
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace").strip()
            if text:
                return text.splitlines()[0].strip().lstrip("vV")
    except OSError:
        pass
    py = base / "blog_studio.py"
    try:
        for line in py.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("VERSION") and "=" in line:
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
                if value:
                    return value.lstrip("vV")
    except OSError:
        pass
    return ""


# ---------------------------------------------------------------------------
# 네트워크 (타임아웃 짧게)
# ---------------------------------------------------------------------------

def _request(url, timeout=None):
    timeout = DEFAULT_TIMEOUT if timeout is None else float(timeout)
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Cache-Control": "no-cache",
    })
    return urllib.request.urlopen(req, timeout=timeout)


def fetch_text(url, timeout=None):
    """URL 본문을 문자열로. 실패하면 예외를 그대로 올린다(호출부가 잡는다)."""
    with _request(url, timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def download_file(url, dest, timeout=None):
    """URL 을 dest 경로로 저장하고 그 경로를 돌려준다."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with _request(url, timeout) as resp, open(dest, "wb") as f:
        shutil.copyfileobj(resp, f)
    return dest


def _short_error(exc):
    """경고 한 줄에 넣을 짧은 오류 이름."""
    if isinstance(exc, urllib.error.HTTPError):
        return "HTTP %s" % exc.code
    if isinstance(exc, urllib.error.URLError):
        reason = getattr(exc, "reason", "") or ""
        return str(reason)[:60] or "네트워크 오류"
    if isinstance(exc, TimeoutError):
        return "시간 초과"
    text = str(exc).strip().splitlines()
    return (text[0][:60] if text else exc.__class__.__name__)


# ---------------------------------------------------------------------------
# 안전한 압축 해제 · 덮어쓰기
# ---------------------------------------------------------------------------

def _is_protected(rel):
    """상대 경로가 사용자 데이터·설정이면 True."""
    parts = Path(rel).parts
    if not parts:
        return True
    if parts[0] in PROTECTED_NAMES:
        return True
    if any(part in ("__pycache__", ".git") for part in parts):
        return True
    name = parts[-1]
    if name in PROTECTED_NAMES:
        return True
    if name.startswith(".env") and name != ".env.example":
        return True
    return name.endswith((".pyc", ".log", ".tmp", ".bak"))


def safe_extract(zf, dest):
    """zip 을 dest 에 푼다. 경로 탈출(../·절대경로)·심볼릭 링크는 건너뛴다."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for info in zf.infolist():
        name = info.filename.replace("\\", "/")
        if not name or name.endswith("/"):
            continue
        if name.startswith("/") or ".." in Path(name).parts:
            continue
        mode = (info.external_attr >> 16) & 0o170000
        if mode == 0o120000:  # 심볼릭 링크
            continue
        target = dest / name
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)
        except OSError:
            continue
    return dest


def package_root(extracted):
    """깃허브 archive zip 은 `trader315-blog-studio-main/` 폴더 하나로 시작한다."""
    extracted = Path(extracted)
    entries = [p for p in extracted.iterdir()]
    dirs = [p for p in entries if p.is_dir()]
    if len(dirs) == 1 and not (extracted / "blog_studio.py").exists():
        return dirs[0]
    if (extracted / "blog_studio.py").exists():
        return extracted
    for d in dirs:
        if (d / "blog_studio.py").exists():
            return d
    raise UpdateError("내려받은 파일 안에 blog_studio.py 가 없습니다")


def _copy_file(src, dst):
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def install_from_tree(tree, target, now=None):
    """zip 을 푼 폴더(tree)의 **코드 파일만** target 폴더에 덮어쓴다.

    돌려주는 값: {"updated": [...], "removed": [...]}
    `.env` · `data/` · `~/.trader315` 는 목록에 없으므로 절대 건드리지 않는다.
    """
    tree = Path(tree)
    target = Path(target)
    if not (tree / "blog_studio.py").is_file():
        raise UpdateError("업데이트 파일에 blog_studio.py 가 없습니다")
    updated = []
    removed = []
    stamp = now if now is not None else time.time()

    for name in CODE_FILES:
        src = tree / name
        if not src.is_file():
            continue
        rel = Path(name)
        if _is_protected(rel):
            continue
        dst = target / rel
        _copy_file(src, dst)
        try:
            os.utime(dst, (stamp, stamp))
        except OSError:
            pass
        updated.append(name)

    for folder in CODE_DIRS:
        src_dir = tree / folder
        if not src_dir.is_dir():
            continue
        for src in sorted(src_dir.rglob("*")):
            if not src.is_file():
                continue
            rel = src.relative_to(tree)
            if _is_protected(rel):
                continue
            dst = target / rel
            _copy_file(src, dst)
            try:
                os.utime(dst, (stamp, stamp))
            except OSError:
                pass
            updated.append(rel.as_posix())
        # 새 버전에서 빠진 코드 파일만 정리한다 (web/·tests/ 안, 사용자 파일은 그대로)
        dst_dir = target / folder
        if dst_dir.is_dir():
            for old in sorted(dst_dir.rglob("*")):
                if not old.is_file():
                    continue
                rel_in = old.relative_to(dst_dir)
                if _is_protected(Path(folder) / rel_in):
                    continue
                # 코드 파일만 정리한다 (.png·.jpg 같은 사용자 파일은 그대로 둔다)
                if old.suffix.lower() not in CODE_SUFFIXES:
                    continue
                if not (src_dir / rel_in).is_file():
                    try:
                        old.unlink()
                        removed.append((Path(folder) / rel_in).as_posix())
                    except OSError:
                        pass
    return {"updated": updated, "removed": removed}


def apply_zip(zip_path, target, now=None):
    """zip 파일 하나로 업데이트를 적용한다 (테스트·--file 복구용)."""
    zip_path = Path(zip_path)
    with tempfile.TemporaryDirectory(prefix="trader315_update_") as tmp:
        try:
            with zipfile.ZipFile(zip_path) as zf:
                bad = zf.testzip()
                if bad is not None:
                    raise UpdateError("압축 파일이 깨졌습니다 (%s)" % bad)
                safe_extract(zf, tmp)
        except zipfile.BadZipFile as exc:
            raise UpdateError("압축 파일을 읽지 못했습니다 (%s)" % exc)
        root = package_root(tmp)
        return install_from_tree(root, target, now=now)


# ---------------------------------------------------------------------------
# 실행
# ---------------------------------------------------------------------------

def _say(out, message):
    if out is not None:
        try:
            out(message)
        except Exception:  # noqa: BLE001 — 출력 실패로 업데이트를 막지 않는다
            pass


def run(base_dir=None, timeout=None, force=False, check_only=False, quiet=False,
        out=print, remote_version=None, fetch=None, download=None,
        version_url=None, archive_url=None):
    """확인 → (필요하면) 내려받아 덮어쓰기. 어떤 경우에도 예외를 밖으로 내지 않는다.

    돌려주는 값: {"status": "offline"|"same"|"updated"|"available"|"error"|"skipped",
                  "local": "1.0.23", "remote": "1.0.24", "updated": [...], "message": "..."}
    """
    base = Path(base_dir or BASE_DIR)
    fetch = fetch or fetch_text
    download = download or download_file
    version_url = version_url or VERSION_URL
    archive_url = archive_url or ARCHIVE_URL
    if timeout is None:
        try:
            timeout = float(os.environ.get("BLOG_STUDIO_UPDATE_TIMEOUT") or DEFAULT_TIMEOUT)
        except (TypeError, ValueError):
            timeout = DEFAULT_TIMEOUT

    local = local_version(base)
    result = {"status": "same", "local": local, "remote": "", "updated": [], "message": ""}

    if os.environ.get("BLOG_STUDIO_NO_AUTO_UPDATE") == "1":
        result["status"] = "skipped"
        return result
    if not (base / "blog_studio.py").is_file():
        result["status"] = "skipped"
        result["message"] = "스튜디오 폴더가 아니라서 자동 업데이트를 건너뜁니다."
        return result

    # 1) 원격 버전 조회 — 실패하면 경고 한 줄만 남기고 조용히 끝낸다
    if remote_version is None:
        try:
            remote_version = fetch(version_url, timeout)
        except Exception as exc:  # noqa: BLE001
            result["status"] = "offline"
            result["message"] = ("%s 새 버전 확인 실패(%s) — 지금 버전(v%s) 그대로 실행합니다."
                                 % (TAG, _short_error(exc), local or "?"))
            _say(out, result["message"])
            return result
    remote = str(remote_version or "").strip().splitlines()
    remote = remote[0].strip().lstrip("vV") if remote else ""
    result["remote"] = remote
    if not remote:
        result["status"] = "offline"
        result["message"] = "%s 깃허브에 VERSION 이 없습니다 — 지금 버전(v%s) 그대로 실행합니다." % (TAG, local or "?")
        _say(out, result["message"])
        return result

    # 2) 비교
    if not force and not is_newer(remote, local):
        if not quiet:
            _say(out, "%s 최신 버전입니다 (v%s)." % (TAG, local or remote))
        return result
    if check_only:
        result["status"] = "available"
        result["message"] = "%s 새 버전 v%s 가 있습니다 (지금 v%s)." % (TAG, remote, local or "?")
        _say(out, result["message"])
        return result

    # 3) 내려받아 덮어쓰기
    _say(out, "%s 새 버전 v%s 발견 — 코드만 받아 옵니다 (지금 v%s)." % (TAG, remote, local or "?"))
    try:
        with tempfile.TemporaryDirectory(prefix="trader315_update_") as tmp:
            zip_path = download(archive_url, Path(tmp) / "main.zip", timeout)
            applied = apply_zip(zip_path, base)
    except Exception as exc:  # noqa: BLE001
        result["status"] = "error"
        result["message"] = ("%s 내려받기 실패(%s) — 지금 버전(v%s) 그대로 실행합니다."
                             % (TAG, _short_error(exc), local or "?"))
        _say(out, result["message"])
        return result

    result["status"] = "updated"
    result["updated"] = applied.get("updated") or []
    # 받은 패키지에 VERSION 이 있으면 로컬 VERSION 도 새 값으로 맞춘다
    new_local = local_version(base) or remote
    result["local"] = new_local
    result["message"] = ("%s v%s → v%s 완료 (파일 %d개). 설정(.env)·data 는 그대로입니다."
                         % (TAG, local or "?", new_local, len(result["updated"])))
    _say(out, result["message"])
    return result


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    try:
        result = run(
            timeout=float(os.environ.get("BLOG_STUDIO_UPDATE_TIMEOUT") or DEFAULT_TIMEOUT),
            force=("--force" in argv),
            check_only=("--check" in argv),
            quiet=("--quiet" in argv),
        )
    except Exception as exc:  # noqa: BLE001 — 업데이트가 스튜디오 실행을 막지 않는다
        print("%s 확인 중 문제가 있었지만 그대로 실행합니다 (%s)." % (TAG, _short_error(exc)))
        return 0
    return 0 if result.get("status") != "error" else 0


if __name__ == "__main__":
    sys.exit(main())
