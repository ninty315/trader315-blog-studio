# -*- coding: utf-8 -*-
"""Trader315 Blog Studio 배포용 ZIP 만들기.

    python build_zip.py                 # downloads/Trader315_BlogStudio_v{버전}.zip
    python build_zip.py --out 폴더      # 다른 곳에 만들기

- 개인 키(data/config.json · .env)·사용량 기록·캐시·__pycache__·.git 은 넣지 않습니다.
- 넣는 것: blog_studio.py, auto_update.py, VERSION, .gitignore, web/*, tests/*,
  README.md, .env.example, 실행 bat 2개
- `data/` 폴더는 기본 가이드까지 전부 빼니다(학습 글·API 키·사용량이 섞여 있음).
  기존 폴더에 덮어쓰면 지금 쓰는 data/ 가 그대로 유지되고, v1.0.19 이후는
  `~/.trader315` 자동 백업에서도 다시 불러옵니다.
"""

import argparse
import sys
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
APP_NAME = "Trader315_BlogStudio"

# 폴더 안에서 통째로 넣을 것들
INCLUDE_DIRS = ("web", "tests")
# 넣지 않을 파일·폴더 (개인 정보·캐시)
SKIP_NAMES = {
    "config.json", "usage.json", "links_sync.json", "hot_issues.json",
    "macro_news.json", "link_map.json", ".env", "build_zip.py",
}
SKIP_DIRS = {"__pycache__", "drafts", "photos", ".git"}


def app_version(root):
    path = root / "blog_studio.py"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("VERSION"):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("blog_studio.py 에서 VERSION 을 찾지 못했습니다.")


def collect(root):
    files = []
    for name in ("blog_studio.py", "auto_update.py", "VERSION", ".gitignore",
                 "README.md", ".env.example", "start_blog_studio.bat",
                 "Trader315_블로그_스튜디오.bat"):
        path = root / name
        if path.exists():
            files.append(path)
    for name in INCLUDE_DIRS:
        base = root / name
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_dir():
                continue
            rel = path.relative_to(root)
            if SKIP_DIRS & set(rel.parts) or path.name in SKIP_NAMES:
                continue
            if path.suffix == ".pyc":
                continue
            files.append(path)
    # data/ 는 통째로 뺀다 (학습 글·API 키·사용량). 덮어쓰기 설치에서는 기존 data/ 가 유지된다.
    return files


def main(argv=None):
    parser = argparse.ArgumentParser(description="Trader315 Blog Studio 배포 ZIP 만들기")
    parser.add_argument("--out", default=str(BASE_DIR.parent.parent / "downloads"))
    parser.add_argument("--root", default=str(BASE_DIR))
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    version = app_version(root)
    top = "%s_v%s" % (APP_NAME, version)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / ("%s.zip" % top)

    files = collect(root)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            zf.write(path, "%s/%s" % (top, path.relative_to(root).as_posix()))

    size = out_path.stat().st_size
    print("%s  (%d개 파일, %.1f KB)" % (out_path, len(files), size / 1024.0))
    for path in files:
        print("  + %s" % path.relative_to(root).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
