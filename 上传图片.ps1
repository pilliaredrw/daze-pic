# 拖拽图片到本文件上，或右键 → 使用 PowerShell 运行
# 会把参数里所有图片上传到 pic.daze.su，并打印 Markdown
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = "C:\Program Files\Python312\python.exe"
if (-not (Test-Path $py)) { $py = "python" }

if ($args.Count -eq 0) {
    Write-Host "用法：把图片拖到此脚本上，或 上传图片.ps1 -Files a.png,b.jpg [-Album 2026-12]"
    exit 1
}

$files = @()
$album = $null
for ($i = 0; $i -lt $args.Count; $i++) {
    if ($args[$i] -eq "-Album" -and $i + 1 -lt $args.Count) { $album = $args[$i + 1]; $i++; continue }
    $files += $args[$i]
}

$cmd = @("$here\scripts\upload.py") + $files
if ($album) { $cmd += @("--album", $album) }

& $py @cmd
