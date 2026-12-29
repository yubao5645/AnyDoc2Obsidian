# 打包 AnyDoc2Obsidian 悬浮版（桌面悬浮球 + 小窗口）成单文件 exe
# 用法：powershell -ExecutionPolicy Bypass -File build_float.ps1
#
# 注意：只打包悬浮版，不碰已有的原版 exe。

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONIOENCODING = "utf-8"

Write-Host "开始打包悬浮版…" -ForegroundColor Cyan

python -m PyInstaller --noconfirm --clean --onefile --console --name "AnyDoc2Obsidian-Float" `
    --exclude-module torch `
    --exclude-module torchvision `
    --exclude-module scipy `
    --exclude-module pandas `
    --exclude-module matplotlib `
    --exclude-module cv2 `
    --exclude-module sympy `
    --exclude-module onnxruntime `
    --exclude-module IPython `
    --exclude-module pymupdf.layout `
    --exclude-module pymupdf4llm `
    --hidden-import pymupdf `
    --hidden-import lxml.etree `
    --hidden-import lxml._elementpath `
    --hidden-import PIL._tkinter_finder `
    main_float.py

if ($LASTEXITCODE -ne 0) {
    Write-Host "打包失败" -ForegroundColor Red
    exit 1
}

$src = Join-Path $PSScriptRoot "dist\AnyDoc2Obsidian-Float.exe"
$dst = Join-Path $PSScriptRoot "dist\Obsidian转换工具-悬浮版.exe"

if (-not (Test-Path $src)) {
    Write-Host "找不到产物：$src" -ForegroundColor Red
    exit 1
}

# 另存为中文名（重命名，避免留两个一模一样的文件）
if ($src -ne $dst) {
    Move-Item $src $dst -Force
}

$size = [math]::Round((Get-Item $dst).Length / 1MB, 1)
Write-Host "完成：$dst（$size MB）" -ForegroundColor Green
