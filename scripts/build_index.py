#!/usr/bin/env python3
"""在服务器上扫描 /srv/pic，生成 index.json（画廊页数据源）。

    python3 build_index.py            # 生成 /srv/pic/index.json
    python3 build_index.py --prune    # 额外列出 90 天前的原图，供人工清理
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("PIC_ROOT", "/srv/pic"))
WEB = ROOT / "web"
RAW = ROOT / "raw"
OUT = ROOT / "index.json"


def sha1_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prune", action="store_true")
    args = ap.parse_args()

    items = []
    if WEB.exists():
        for path in sorted(WEB.rglob("*")):
            if not path.is_file() or path.name.startswith("."):
                continue
            rel = path.relative_to(WEB).as_posix()
            parts = rel.split("/")
            album = f"{parts[0]}-{parts[1]}" if len(parts) >= 3 else "misc"
            raw_name = None
            raw_dir = RAW / parts[0] / parts[1] if len(parts) >= 3 else None
            if raw_dir and raw_dir.exists():
                stem = path.stem
                for cand in raw_dir.iterdir():
                    if cand.is_file() and cand.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".avif"}:
                        if sha1_file(cand).startswith(stem) or len(stem) >= 12:
                            raw_name = cand.name
                            break
            items.append(
                {
                    "name": (RAW / parts[0] / parts[1] / raw_name).name if raw_name else path.name,
                    "web": f"/web/{rel}",
                    "raw": f"/raw/{rel.rsplit('/', 1)[0]}/{raw_name}" if raw_name else None,
                    "album": album,
                    "size": path.stat().st_size,
                    "sha1": path.stem,
                }
            )

    items.sort(key=lambda x: (x["album"], x["web"]), reverse=True)
    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "items": items,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT} ({len(items)} images)")

    if args.prune:
        cutoff = time.time() - 90 * 86400
        old = [
            p
            for p in RAW.rglob("*")
            if p.is_file() and p.stat().st_mtime < cutoff and not p.name.startswith(".")
        ]
        total = sum(p.stat().st_size for p in old)
        print(f"90 天前的原图：{len(old)} 个，共 {total / 1024 / 1024:.1f} MB")
        for p in old[:20]:
            print(" ", p.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
