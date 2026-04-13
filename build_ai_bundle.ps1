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
    throw "找不到可用的 Python 解释器，无法生成 Zip64 压缩包。"
}

$python = [string]($pythonCandidates | Select-Object -Unique | Select-Object -First 1)

$bundleName = "AI 诸葛亮-赛博算卦机 一站式"
$bundleRoot = Join-Path $projectRoot "dist\$bundleName"
$appExe = Join-Path $projectRoot "dist\AI 诸葛亮-赛博算卦机.exe"
$lmsRoot = Join-Path $env:USERPROFILE ".lmstudio"
$modelDir = Join-Path $lmsRoot "models\lmstudio-community\gemma-4-E2B-it-GGUF"
$modelFile = Join-Path $modelDir "gemma-4-E2B-it-Q4_K_M.gguf"
$llamaRuntimeDir = Join-Path $projectRoot "build\llama_cpp_cpu"
$llamaRuntimeZip = Join-Path $projectRoot "build\llama-b8771-bin-win-cpu-x64.zip"
$runtimeNames = @(
    "llama-server.exe",
    "llama.dll",
    "mtmd.dll",
    "libomp140.x86_64.dll"
)

if (-not (Test-Path $appExe)) {
    throw "找不到 AI 版 exe，请先运行 build_exe.ps1。"
}

if (-not (Test-Path $modelFile)) {
    throw "找不到 Gemma 4 E2B 主模型，请先完成模型下载。"
}

if (-not (Test-Path $llamaRuntimeDir)) {
    if (Test-Path $llamaRuntimeZip) {
        Expand-Archive -LiteralPath $llamaRuntimeZip -DestinationPath $llamaRuntimeDir -Force
    } else {
        throw "找不到 llama.cpp 独立运行时。请先把官方 Windows CPU 版解压到 build\\llama_cpp_cpu。"
    }
}

if (-not (Test-Path (Join-Path $llamaRuntimeDir "llama-server.exe"))) {
    throw "llama.cpp 运行时不完整，缺少 llama-server.exe。"
}

if (Test-Path $bundleRoot) {
    Remove-Item -LiteralPath $bundleRoot -Recurse -Force
}

New-Item -ItemType Directory -Force -Path $bundleRoot | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $bundleRoot "ai_seed\llama_cpp") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $bundleRoot "ai_seed\models\lmstudio-community\gemma-4-E2B-it-GGUF") | Out-Null

Copy-Item -LiteralPath $appExe -Destination (Join-Path $bundleRoot "AI 诸葛亮-赛博算卦机.exe") -Force
Copy-Item -LiteralPath $modelFile -Destination (Join-Path $bundleRoot "ai_seed\models\lmstudio-community\gemma-4-E2B-it-GGUF\gemma-4-E2B-it-Q4_K_M.gguf") -Force

Get-ChildItem -LiteralPath $llamaRuntimeDir -File | Where-Object {
    $_.Name -in $runtimeNames -or $_.Name -like "ggml*.dll"
} | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $bundleRoot "ai_seed\llama_cpp\$($_.Name)") -Force
}

$readme = @"
AI 诸葛亮-赛博算卦机 一站式

使用方法：
1. 把整个文件夹完整发给对方，或者压缩成 zip 再发。
2. 对方解压后，双击「AI 诸葛亮-赛博算卦机.exe」。
3. 程序启动后会在后台自动预热本地 Gemma 4 E2B。
4. 输入问题后，程序会先整理问题，再起卦，并给出 AI 解读。

说明：
- 这版不需要 LM Studio，AI 由内置 llama.cpp 独立运行。
- 已附带 Gemma 4 E2B 主模型。
- 首次启动和首次 AI 调用可能需要一点时间加载模型。
- 如果对方电脑性能较弱，AI 解读会比纯规则版慢一些。
- 如果显示 Gemma 不可用，请点击程序里的「导出诊断包」，把生成的 zip 发回给开发者。
"@

Set-Content -LiteralPath (Join-Path $bundleRoot "使用说明.txt") -Value $readme -Encoding UTF8

$zipPath = Join-Path $projectRoot "dist\$bundleName.zip"
if (Test-Path $zipPath) {
    Remove-Item -LiteralPath $zipPath -Force
}

$zipSource = $bundleRoot.Replace("'", "''")
$zipTarget = $zipPath.Replace("'", "''")
$zipScriptPath = Join-Path $projectRoot "dist\__zip_bundle_tmp.py"

$zipScript = @"
import os
import zipfile

source = r'$zipSource'
target = r'$zipTarget'

with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
    for root, _, files in os.walk(source):
        for name in files:
            full_path = os.path.join(root, name)
            relative_path = os.path.relpath(full_path, os.path.dirname(source))
            archive.write(full_path, relative_path)
"@

Set-Content -LiteralPath $zipScriptPath -Value $zipScript -Encoding UTF8
& $python $zipScriptPath

if ($LASTEXITCODE -ne 0) {
    throw "Zip64 压缩失败。"
}

Remove-Item -LiteralPath $zipScriptPath -Force

Write-Host ""
Write-Host "一站式包完成："
Write-Host $bundleRoot
Write-Host $zipPath
