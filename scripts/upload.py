#!/usr/bin/env python3
"""上传图片到 pic.daze.su 并重建索引。

用法：
    python scripts/upload.py a.png b.jpg            # 默认相册 = 当月
    python scripts/upload.py img/*.png --album 2026-12
    python scripts/upload.py --no-webp a.png        # 跳过转换

依赖：Python 3.9+、OpenSSH 客户端；Pillow 可选（有则转 webp）。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

HOST = os.environ.get("PIC_HOST", "47.76.32.149")
USER = os.environ.get("PIC_USER", "root")
REMOTE = "/srv/pic"
MAX_EDGE = 2560
QUALITY = 82


def sha1_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def to_webp(src: Path, dst: Path) -> bool:
    try:
        from PIL import Image
    except ImportError:
        print("! 没装 Pillow，直接复制原图（不压缩）", file=sys.stderr)
        return False
    with Image.open(src) as im:
        im = im.convert("RGB")
        w, h = im.size
        scale = max(w, h) / MAX_EDGE
        if scale > 1:
            im = im.resize((round(w / scale), round(h / scale)), Image.LANCZOS)
        dst.parent.mkdir(parents=True, exist_ok=True)
        im.save(dst, "WEBP", quality=QUALITY, method=6)
    return True


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--album", default=date.today().strftime("%Y-%m"))
    ap.add_argument("--no-webp", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    tag = args.album.replace("-", "/")
    staging = Path(__file__).resolve().parent.parent / ".staging" / args.album
    staging.mkdir(parents=True, exist_ok=True)

    uploaded: list[tuple[Path, str, str]] = []
    for src in args.files:
        if not src.is_file():
            print(f"! 跳过（不存在）{src}", file=sys.stderr)
            continue
        digest = sha1_file(src)
        stem = digest[:12]
        raw_dst = staging / "raw" / args.album / src.name
        raw_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, raw_dst)

        web_dst = staging / "web" / args.album / f"{stem}.webp"
        if args.no_webp:
            web_dst = staging / "web" / args.album / f"{stem}{src.suffix.lower()}"
            web_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, web_dst)
        else:
            to_webp(src, web_dst)

        remote_raw = f"{REMOTE}/raw/{tag}/{src.name}"
        remote_web = f"{REMOTE}/web/{tag}/{web_dst.name}"
        print(f"{src.name} -> web={remote_web}")
        if not args.dry_run:
            run(["ssh", f"{USER}@{HOST}", f"mkdir -p {REMOTE}/raw/{tag} {REMOTE}/web/{tag}"])
            run(["scp", "-q", str(raw_dst), f"{USER}@{HOST}:{remote_raw}"])
            run(["scp", "-q", str(web_dst), f"{USER}@{HOST}:{remote_web}"])
        uploaded.append((src, remote_web, digest))

    if uploaded and not args.dry_run:
        run(["scp", "-q", str(Path(__file__).with_name("build_index.py")), f"{USER}@{HOST}:{REMOTE}/build_index.py"])
        run(["ssh", f"{USER}@{HOST}", f"python3 {REMOTE}/build_index.py"])

    print("\n可直接粘贴的 Markdown：\n")
    for src, web, _ in uploaded:
        alt = src.stem
        print(f"![{alt}](https://pic.daze.su{web})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
