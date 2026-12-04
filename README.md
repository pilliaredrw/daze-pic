# daze-pic

`pic.daze.su` 图床。上传只走 SSH 密钥，服务器公网只读。

## 目录（服务器）

```
/srv/pic/
  raw/2026/12/xxx.png     原图，按年月存放
  web/2026/12/xxx.webp    压缩版（长边 2560，q=82），文件名用内容 sha1
  index.json              画廊索引（脚本生成）
  index.html              画廊页（本仓库 public/ 部署而来）
```

`web/` 里的文件名是内容哈希，所以可以在 Caddy 里对 `/web/*` 放心开一年强缓存。

## 上传

```powershell
# 本机，需要 Python + Pillow + OpenSSH
python scripts\upload.py ..\图片\a.png ..\图片\b.jpg --album 2026-12
```

脚本做四件事：转 webp → 原图与 webp 一起 scp → 远程重跑 `build_index.py` → 打印可直接粘进博客的 Markdown。

`上传图片.ps1` 是给资源管理器右键/拖拽用的薄包装，效果相同。

## 部署

```bash
# 服务器上（一次性）
sudo install -d /srv/pic/{raw,web}
sudo rsync -a public/ /srv/pic/
```

Caddy（已有站点时追加，见 `Caddyfile.pic`）：

```
pic.daze.su {
    root * /srv/pic
    encode gzip zstd
    @immutable path /web/* /raw/*
    header @immutable Cache-Control "public, max-age=31536000, immutable"
    file_server
}
```

DNS：`pic.daze.su A 47.76.32.149`（灰云），Caddy 自动签证书。

## 索引格式

```json
{
  "generated_at": "2026-12-04T10:00:00+00:00",
  "items": [
    {
      "name": "a.png",
      "web": "/web/2026/12/6f1c2b9a3d4e.webp",
      "raw": "/raw/2026/12/a.png",
      "album": "2026-12",
      "size": 183424,
      "sha1": "6f1c2b9a3d4e..."
    }
  ]
}
```

## 注意

- 服务器 40GB 盘，原图长期堆会满；`build_index.py --prune` 可以列出超 90 天的原图，由你决定删不删。
- 不要把私密图放进来：`raw/` 与 `web/` 都是公开可访问路径。
