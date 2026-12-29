# 打包 AnyDoc2Obsidian 成单文件 exe
# 用法：powershell -ExecutionPolicy Bypass -File build.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONIOENCODING = "utf-8"

Write-Host "开始打包…" -ForegroundColor Cyan

# 说明：
#   pymupdf 没有官方 PyInstaller hook，不能 --collect-all（会把 layout + onnxruntime +
#   torch/scipy 全拉进来，exe 会膨胀到 300MB+）。这里只让它按 import 关系收集核心文件，
#   再显式排除用不到的重型包。
python -m PyInstaller --noconfirm --clean --onefile --console --name "AnyDoc2Obsidian" `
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
    main.py

if ($LASTEXITCODE -ne 0) {
    Write-Host "打包失败" -ForegroundColor Red
    exit 1
}

$src = Join-Path $PSScriptRoot "dist\AnyDoc2Obsidian.exe"
$dst = Join-Path $PSScriptRoot "dist\Obsidian转换工具.exe"

if (-not (Test-Path $src)) {
    Write-Host "找不到产物：$src" -ForegroundColor Red
    exit 1
}

# 另存为中文名
if ($src -ne $dst) {
    Move-Item $src $dst -Force
}

$size = [math]::Round((Get-Item $dst).Length / 1MB, 1)
Write-Host "完成：$dst（$size MB）" -ForegroundColor Green
