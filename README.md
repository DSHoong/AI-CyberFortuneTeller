# AI 诸葛亮-赛博算卦机

一个离线桌面版赛博算卦机，支持输入问题、六爻起卦、64 卦推导、动爻 / 之卦分析，以及本地 Gemma + llama.cpp 卦后解读。

## 功能

- 输入求卦问题，并由本地 AI 整理问题。
- 从初爻到上爻逐步动画显示六爻结果。
- 显示阴、阳、老阴、老阳与动爻说明。
- 根据六爻结果推导本卦、动卦 / 之卦。
- 使用 `64gua ver 2.xlsx` 作为卦象资料库。
- 可导出诊断包，方便定位本地 AI 启动或推理问题。
- 右侧结果、AI 解读、运算日志模块可拖动调整大小。

## 目录

- `cyber_gua.py`：PC 桌面版主程序。
- `assets/`：卦象 Excel 数据与图标。
- `build_exe.ps1`：打包单 exe。
- `build_ai_bundle.ps1`：制作一站式 AI 分发包。
- `legacy/`：旧版本代码归档。
## GitHub 上传说明

仓库只提交源码、脚本和小型资源文件。不要把以下内容提交到 GitHub：

- `dist/AI 诸葛亮-赛博算卦机 一站式.zip`
- `ai_seed/`
- `.gguf` 模型文件
- `build/` 里的 llama.cpp 运行时
- 诊断包和日志
- `android-app/`

原因是 Gemma 模型和一站式 zip 超过 GitHub 普通仓库单文件限制。分发给朋友时，请使用本机生成的 `dist/AI 诸葛亮-赛博算卦机 一站式.zip`。

如果要把一站式包放到 GitHub，请使用 GitHub Release，并把 zip 切成多个小于 2 GiB 的分卷文件后上传。

## 打包 PC 版

先确保本机已有：

- Python 3.12
- PyInstaller
- `assets/64gua ver 2.xlsx`
- `assets/gua.ico`

生成 exe：

```powershell
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

制作一站式 AI 包需要额外准备：

- Gemma GGUF 模型：`%USERPROFILE%\.lmstudio\models\lmstudio-community\gemma-4-E2B-it-GGUF\gemma-4-E2B-it-Q4_K_M.gguf`
- llama.cpp Windows CPU 运行时：解压到 `build\llama_cpp_cpu`

制作一站式 zip：

```powershell
powershell -ExecutionPolicy Bypass -File .\build_ai_bundle.ps1
```

## 本地 AI 说明

PC 版不依赖 LM Studio。程序会把随包附带的 llama.cpp 和 Gemma 模型复制或链接到一个英文路径的本地运行目录，再启动 `llama-server.exe`。

如果 AI 不可用，程序会自动退回规则版解读，并允许导出诊断包。
