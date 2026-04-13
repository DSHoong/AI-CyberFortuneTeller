$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

$pythonCandidates = @()
$preferredPython = Join-Path $env:APPDATA "uv\python\cpython-3.12.11-windows-x86_64-none\python.exe"
if (Test-Path $preferredPython) {
    $pythonCandidates += $preferredPython
}

$fallbackPython = Get-ChildItem (Join-Path $env:APPDATA "uv\python") -Filter python.exe -Recurse -ErrorAction SilentlyContinue |
    Sort-Object FullName -Descending |
    Select-Object -First 1 -ExpandProperty FullName
if ($fallbackPython -and (Test-Path $fallbackPython)) {
    $pythonCandidates += $fallbackPython
}

if (-not $pythonCandidates) {
    throw "找不到可用的 Python 解释器，请先安装 Python 或 uv Python。"
}

$python = [string]($pythonCandidates | Select-Object -Unique | Select-Object -First 1)
& $python -c "import importlib.util, sys; sys.exit(0 if importlib.util.find_spec('PyInstaller') else 1)"
if ($LASTEXITCODE -ne 0) {
    Write-Host "PyInstaller 未安装，正在尝试安装..."
    & $python -m pip install pyinstaller --break-system-packages
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller 安装失败，无法继续打包。"
    }
}

$name = "AI 诸葛亮-赛博算卦机"
$scriptPath = Join-Path $projectRoot "cyber_gua.py"
$iconPath = Join-Path $projectRoot "assets\gua.ico"
$dataWorkbook = Join-Path $projectRoot "assets\64gua ver 2.xlsx"
$dataIcon = Join-Path $projectRoot "assets\gua.ico"

& $python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name $name `
    --icon $iconPath `
    --add-data "$dataWorkbook;assets" `
    --add-data "$dataIcon;assets" `
    $scriptPath

if ($LASTEXITCODE -ne 0) {
    throw "打包失败。"
}

Write-Host ""
Write-Host "打包完成："
Write-Host (Join-Path $projectRoot "dist\$name.exe")
