from __future__ import annotations

import datetime as dt
import json
import os
import random
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import messagebox


APP_TITLE = "AI 诸葛亮-赛博算卦机"
BASE_WINDOW_WIDTH = 1520
BASE_WINDOW_HEIGHT = 980
API_BASE = "http://127.0.0.1:1234/v1"
AI_MODEL_NAME = "google/gemma-4-e2b"
MODEL_DIR_PARTS = ("lmstudio-community", "gemma-4-E2B-it-GGUF")
MODEL_FILENAME = "gemma-4-E2B-it-Q4_K_M.gguf"
AI_MODEL_ID = AI_MODEL_NAME
LLAMA_SERVER_FOLDER = "llama_cpp"
LLAMA_SERVER_EXE = "llama-server.exe"

UI = {
    "app_bg": "#2B1E16",
    "header_bg": "#2B1E16",
    "panel_left": "#3B281C",
    "panel_right": "#442D20",
    "panel_mid": "#56392B",
    "panel_soft": "#684737",
    "panel_deep": "#2F2018",
    "canvas_bg": "#251811",
    "border": "#8A664B",
    "accent": "#E6A85C",
    "accent_soft": "#F4D3A6",
    "button_primary": "#E9B44C",
    "button_secondary": "#D78B57",
    "button_text_dark": "#2F1C12",
    "text_primary": "#FFF7EA",
    "text_secondary": "#F2DDC2",
    "text_muted": "#D8BC9F",
    "text_soft": "#C5A78C",
    "success": "#D7F0A8",
    "warning": "#FFD68A",
    "danger": "#FFB097",
    "history": "#D7F0A8",
}

WORKBOOK_NAMESPACE = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NAMESPACE = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

HEADER_TO_KEY = {
    "卦名": "name",
    "卦符": "symbol",
    "五行": "element",
    "吉凶": "luck",
    "卦辞": "text",
    "卦辞白话文": "white_text",
    "决策": "decision",
    "电竞游戏": "esports",
    "财经": "finance",
    "运势": "fortune",
    "人际关系": "relationship",
    "健康": "health",
    "方位": "direction",
}

LINE_NAMES = ("初爻", "二爻", "三爻", "四爻", "五爻", "上爻")

LINE_TYPE_META: dict[int, dict[str, Any]] = {
    6: {"label": "老阴", "polarity": "阴", "is_yang": False, "is_moving": True, "marker": "×", "description": "阴爻发动，后续会转为阳。", "line_color": "#F3C96D"},
    7: {"label": "阳", "polarity": "阳", "is_yang": True, "is_moving": False, "marker": "", "description": "静爻，当前能量偏主动、外放。", "line_color": "#E7AE4A"},
    8: {"label": "阴", "polarity": "阴", "is_yang": False, "is_moving": False, "marker": "", "description": "静爻，当前能量偏收敛、承载。", "line_color": "#E29C76"},
    9: {"label": "老阳", "polarity": "阳", "is_yang": True, "is_moving": True, "marker": "○", "description": "阳爻发动，后续会转为阴。", "line_color": "#D96C4F"},
}

TRIGRAMS_BY_BITS = {
    (1, 1, 1): {"name": "乾", "nature": "天"},
    (1, 1, 0): {"name": "兑", "nature": "泽"},
    (1, 0, 1): {"name": "离", "nature": "火"},
    (1, 0, 0): {"name": "震", "nature": "雷"},
    (0, 1, 1): {"name": "巽", "nature": "风"},
    (0, 1, 0): {"name": "坎", "nature": "水"},
    (0, 0, 1): {"name": "艮", "nature": "山"},
    (0, 0, 0): {"name": "坤", "nature": "地"},
}

HEXAGRAM_BY_TRIGRAMS = {
    ("乾", "乾"): "乾", ("乾", "兑"): "夬", ("乾", "离"): "大有", ("乾", "震"): "大壮",
    ("乾", "巽"): "小畜", ("乾", "坎"): "需", ("乾", "艮"): "大畜", ("乾", "坤"): "泰",
    ("兑", "乾"): "履", ("兑", "兑"): "兑", ("兑", "离"): "睽", ("兑", "震"): "归妹",
    ("兑", "巽"): "中孚", ("兑", "坎"): "节", ("兑", "艮"): "损", ("兑", "坤"): "临",
    ("离", "乾"): "同人", ("离", "兑"): "革", ("离", "离"): "离", ("离", "震"): "丰",
    ("离", "巽"): "家人", ("离", "坎"): "既济", ("离", "艮"): "贲", ("离", "坤"): "明夷",
    ("震", "乾"): "无妄", ("震", "兑"): "随", ("震", "离"): "噬嗑", ("震", "震"): "震",
    ("震", "巽"): "益", ("震", "坎"): "屯", ("震", "艮"): "颐", ("震", "坤"): "复",
    ("巽", "乾"): "姤", ("巽", "兑"): "大过", ("巽", "离"): "鼎", ("巽", "震"): "恒",
    ("巽", "巽"): "巽", ("巽", "坎"): "井", ("巽", "艮"): "蛊", ("巽", "坤"): "升",
    ("坎", "乾"): "讼", ("坎", "兑"): "困", ("坎", "离"): "未济", ("坎", "震"): "解",
    ("坎", "巽"): "涣", ("坎", "坎"): "坎", ("坎", "艮"): "蒙", ("坎", "坤"): "师",
    ("艮", "乾"): "遯", ("艮", "兑"): "咸", ("艮", "离"): "旅", ("艮", "震"): "小过",
    ("艮", "巽"): "渐", ("艮", "坎"): "蹇", ("艮", "艮"): "艮", ("艮", "坤"): "谦",
    ("坤", "乾"): "否", ("坤", "兑"): "萃", ("坤", "离"): "晋", ("坤", "震"): "豫",
    ("坤", "巽"): "观", ("坤", "坎"): "比", ("坤", "艮"): "剥", ("坤", "坤"): "坤",
}

LUCK_THEME = {
    "大吉": {"accent": "#F6D088", "panel": "#744326"},
    "吉": {"accent": "#F0B677", "panel": "#6D472E"},
    "平": {"accent": "#E6B488", "panel": "#604537"},
    "凶": {"accent": "#ED8C70", "panel": "#70352C"},
}


@dataclass(slots=True)
class LineResult:
    position: int
    total: int
    label: str
    polarity: str
    is_yang: bool
    is_moving: bool
    marker: str
    description: str
    line_color: str

    @property
    def display_name(self) -> str:
        return LINE_NAMES[self.position - 1]


def script_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def resource_path(*parts: str) -> str:
    if hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)
    else:
        base = script_dir()
    return str(base.joinpath(*parts))


def app_side_path(*parts: str) -> Path:
    return script_dir().joinpath(*parts)


def log_dir() -> Path:
    candidates = [
        app_side_path("logs"),
        Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "AI_Zhuge_CyberGua" / "logs",
    ]
    for candidate in candidates:
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            probe = candidate / ".write_test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return candidate
        except Exception:
            continue
    return Path.cwd()


def debug_log_path() -> Path:
    return log_dir() / "ai_debug.log"


def write_debug_log(message: str, **details: Any) -> None:
    try:
        payload = {
            "time": dt.datetime.now().isoformat(timespec="seconds"),
            "message": message,
            **details,
        }
        with debug_log_path().open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False, default=str))
            handle.write("\n")
    except Exception:
        pass


def file_diagnostic(path: Path) -> dict[str, Any]:
    try:
        exists = path.exists()
        return {
            "path": str(path),
            "exists": exists,
            "is_file": path.is_file() if exists else False,
            "is_dir": path.is_dir() if exists else False,
            "size_bytes": path.stat().st_size if exists and path.is_file() else None,
        }
    except Exception as exc:
        return {"path": str(path), "error": str(exc)}


def _cell_text(cell: ET.Element, shared_strings: list[str]) -> str:
    value = cell.find(WORKBOOK_NAMESPACE + "v")
    inline = cell.find(WORKBOOK_NAMESPACE + "is")
    if inline is not None:
        return "".join(text.text or "" for text in inline.iter() if text.tag.endswith("}t"))
    if value is None:
        return ""
    if cell.attrib.get("t") == "s":
        return shared_strings[int(value.text)]
    return value.text or ""


def load_hexagram_dataset(workbook_path: str) -> dict[str, dict[str, str]]:
    with zipfile.ZipFile(workbook_path) as archive:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in archive.namelist():
            shared_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for item in shared_root:
                shared_strings.append("".join(text.text or "" for text in item.iter() if text.tag.endswith("}t")))

        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        rel_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels}
        first_sheet = workbook.find(WORKBOOK_NAMESPACE + "sheets")[0]
        rel_id = first_sheet.attrib[REL_NAMESPACE + "id"]
        sheet_target = "xl/" + rel_map[rel_id].lstrip("/")
        sheet_root = ET.fromstring(archive.read(sheet_target))
        rows = sheet_root.find(WORKBOOK_NAMESPACE + "sheetData")

        raw_rows: list[list[str]] = []
        for row in rows:
            raw_rows.append([_cell_text(cell, shared_strings).strip() for cell in row])

    headers = raw_rows[0]
    keys = [HEADER_TO_KEY.get(header, header) for header in headers]
    dataset: dict[str, dict[str, str]] = {}
    for values in raw_rows[1:]:
        entry = {keys[index]: values[index] if index < len(values) else "" for index in range(len(keys))}
        name = entry.get("name", "").strip()
        if name:
            dataset[name] = entry
    if len(dataset) != 64:
        raise ValueError(f"卦象资料数量异常，预期 64 条，实际读取到 {len(dataset)} 条。")
    return dataset


def cast_line(position: int) -> LineResult:
    total = sum(random.choice((2, 3)) for _ in range(3))
    meta = LINE_TYPE_META[total]
    return LineResult(position, total, meta["label"], meta["polarity"], meta["is_yang"], meta["is_moving"], meta["marker"], meta["description"], meta["line_color"])


def line_bits(lines: list[LineResult], changed: bool = False) -> tuple[int, ...]:
    bits: list[int] = []
    for line in lines:
        bit = 1 if line.is_yang else 0
        if changed and line.is_moving:
            bit = 1 - bit
        bits.append(bit)
    return tuple(bits)


def resolve_hexagram(lines: list[LineResult], dataset: dict[str, dict[str, str]], changed: bool = False) -> dict[str, str]:
    bits = line_bits(lines, changed=changed)
    lower = TRIGRAMS_BY_BITS[bits[:3]]
    upper = TRIGRAMS_BY_BITS[bits[3:]]
    hexagram_name = HEXAGRAM_BY_TRIGRAMS[(upper["name"], lower["name"])]
    data = dict(dataset[hexagram_name])
    data["upper_trigram"] = upper["name"]
    data["lower_trigram"] = lower["name"]
    data["full_name"] = f"{upper['name']}为{upper['nature']}" if upper["name"] == lower["name"] else f"{upper['nature']}{lower['nature']}{hexagram_name}"
    return data


def moving_line_summary(lines: list[LineResult], changed_hexagram: dict[str, str] | None) -> str:
    moving_lines = [line for line in lines if line.is_moving]
    if not moving_lines:
        return "本次没有动爻，以本卦为主，重点看当前局势与直接指引。"
    labels = "、".join(line.display_name for line in moving_lines)
    count = len(moving_lines)
    rules = {
        1: f"本次有 1 个动爻：{labels}。这一爻触发的变化最关键，变卦代表接下来最明显的发展方向。",
        2: f"本次有 2 个动爻：{labels}。事情已经开始转向，先看本卦现况，再把变卦当成走势提醒。",
        3: f"本次有 3 个动爻：{labels}。变化幅度中等偏强，本卦代表起因，变卦代表局势如何走出来。",
        4: f"本次有 4 个动爻：{labels}。局势正在大幅重组，判断时要更重视变卦给出的结果面。",
        5: f"本次有 5 个动爻：{labels}。几乎整局都在翻面，变卦已经很接近最终落点。",
        6: f"六爻全动：{labels}。这是彻底转局的讯号，除了本卦的起点意义，更要重看变卦作为结果。",
    }
    message = rules[count]
    if changed_hexagram is not None:
        message += f"\n动卦落在「{changed_hexagram['full_name']} {changed_hexagram['symbol']}」：{changed_hexagram['white_text']}"
    return message


def clean_text(text: str) -> str:
    return " ".join(text.replace("\r", " ").replace("\n", " ").split()).strip()


def extract_json_block(raw_text: str) -> dict[str, Any] | None:
    raw_text = raw_text.strip()
    start = raw_text.find("{")
    end = raw_text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        return json.loads(raw_text[start : end + 1])
    except json.JSONDecodeError:
        return None


class LocalGemmaService:
    def __init__(self) -> None:
        self.api_base = API_BASE
        self.model_id = AI_MODEL_ID
        self.home = Path.home()
        self.user_lms_root = self.home / ".lmstudio"
        self.bundled_root = app_side_path("ai_seed")
        self.local_ai_root = self._choose_local_ai_root()
        self._lock = threading.Lock()
        self.server_process: subprocess.Popen[str] | None = None
        write_debug_log(
            "LocalGemmaService initialized",
            diagnostics=self.diagnostics(include_runtime_commands=False),
        )

    def _choose_local_ai_root(self) -> Path:
        candidates = [
            Path(os.environ.get("LOCALAPPDATA", "")) / "AI_Zhuge_CyberGua" / "portable_ai" if os.environ.get("LOCALAPPDATA") else None,
            Path(os.environ.get("TEMP", "")) / "AI_Zhuge_CyberGua" / "portable_ai" if os.environ.get("TEMP") else None,
            Path.cwd() / "portable_ai_cache",
        ]
        for candidate in candidates:
            if candidate is None:
                continue
            try:
                candidate.mkdir(parents=True, exist_ok=True)
                probe = candidate / ".write_test"
                probe.write_text("ok", encoding="utf-8")
                probe.unlink(missing_ok=True)
                return candidate
            except Exception:
                continue
        return app_side_path("portable_ai_cache")

    def bundled_model_file(self) -> Path:
        return self.bundled_root.joinpath("models", *MODEL_DIR_PARTS, MODEL_FILENAME)

    def local_model_file(self) -> Path:
        return self.user_lms_root.joinpath("models", *MODEL_DIR_PARTS, MODEL_FILENAME)

    def portable_model_file(self) -> Path:
        return self.local_ai_root.joinpath("models", *MODEL_DIR_PARTS, MODEL_FILENAME)

    def bundled_server_root(self) -> Path:
        return self.bundled_root / LLAMA_SERVER_FOLDER

    def portable_server_root(self) -> Path:
        return self.local_ai_root / LLAMA_SERVER_FOLDER

    def dev_server_root(self) -> Path:
        return app_side_path("build", "llama_cpp_cpu")

    def server_binary(self) -> Path | None:
        self.bootstrap_portable_assets()
        for root in (self.portable_server_root(), self.bundled_server_root(), self.dev_server_root()):
            candidate = root / LLAMA_SERVER_EXE
            if candidate.exists():
                return candidate
        return None

    def server_model_file(self) -> Path | None:
        self.bootstrap_portable_assets()
        for candidate in (self.portable_model_file(), self.local_model_file(), self.bundled_model_file()):
            if candidate.exists():
                return candidate
        return None

    def server_stdout_log(self) -> Path:
        return log_dir() / "llama_server.out.log"

    def server_stderr_log(self) -> Path:
        return log_dir() / "llama_server.err.log"

    def diagnostics(self, include_runtime_commands: bool = False) -> dict[str, Any]:
        server_binary = self.server_binary()
        data: dict[str, Any] = {
            "app_title": APP_TITLE,
            "frozen": bool(getattr(sys, "frozen", False)),
            "executable": sys.executable,
            "script_dir": str(script_dir()),
            "log_file": str(debug_log_path()),
            "home": str(self.home),
            "USERPROFILE": os.environ.get("USERPROFILE", ""),
            "HOME": os.environ.get("HOME", ""),
            "LOCALAPPDATA": os.environ.get("LOCALAPPDATA", ""),
            "api_base": self.api_base,
            "bundled_root": file_diagnostic(self.bundled_root),
            "local_ai_root": file_diagnostic(self.local_ai_root),
            "bundled_server_root": file_diagnostic(self.bundled_server_root()),
            "portable_server_root": file_diagnostic(self.portable_server_root()),
            "dev_server_root": file_diagnostic(self.dev_server_root()),
            "server_binary": file_diagnostic(server_binary) if server_binary else {"path": "", "exists": False},
            "bundled_model": file_diagnostic(self.bundled_model_file()),
            "portable_model": file_diagnostic(self.portable_model_file()),
            "local_model": file_diagnostic(self.local_model_file()),
            "active_model": file_diagnostic(self.server_model_file()) if self.server_model_file() else {"path": "", "exists": False},
            "server_stdout_log": file_diagnostic(self.server_stdout_log()),
            "server_stderr_log": file_diagnostic(self.server_stderr_log()),
            "server_process_running": bool(self.server_process and self.server_process.poll() is None),
            "server_process_pid": self.server_process.pid if self.server_process and self.server_process.poll() is None else None,
        }
        if include_runtime_commands:
            if server_binary:
                try:
                    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                    result = subprocess.run(
                        [str(server_binary), "--version"],
                        capture_output=True,
                        text=True,
                        timeout=20,
                        creationflags=creationflags,
                    )
                    data["llama_server_version"] = {
                        "returncode": result.returncode,
                        "stdout": (result.stdout or "")[-5000:],
                        "stderr": (result.stderr or "")[-5000:],
                    }
                except Exception as exc:
                    data["llama_server_version"] = {
                        "error": str(exc),
                        "traceback": traceback.format_exc(),
                    }
            try:
                model_payload = self._request("/models", timeout=3)
                data["api_models_response"] = model_payload
            except Exception as exc:
                data["api_models_response"] = {
                    "error": str(exc),
                    "traceback": traceback.format_exc(),
                }
        return data

    def status_summary(self) -> str:
        model_file = self.server_model_file()
        if model_file and model_file.exists():
            size_gb = model_file.stat().st_size / (1024 ** 3)
            return f"Gemma E2B 本地模型已就绪（{size_gb:.2f} GB），启动后会由内置 llama.cpp 直接运行。"
        if self.bundled_model_file().exists():
            return "发现随包附带的 Gemma E2B，启动后会由内置 llama.cpp 本地运行。"
        return "尚未发现 Gemma E2B，本次会先用规则版解读。"

    def bootstrap_portable_assets(self) -> None:
        self.local_ai_root.mkdir(parents=True, exist_ok=True)

        bundled_server_root = self.bundled_server_root()
        portable_server_root = self.portable_server_root()
        if bundled_server_root.exists():
            portable_server_root.mkdir(parents=True, exist_ok=True)
            for source in bundled_server_root.iterdir():
                if not source.is_file():
                    continue
                target = portable_server_root / source.name
                if target.exists() and target.stat().st_size == source.stat().st_size:
                    continue
                shutil.copy2(source, target)
                write_debug_log("Copied portable llama.cpp runtime file", source=str(source), target=str(target))

        bundled_model = self.bundled_model_file()
        portable_model = self.portable_model_file()
        if bundled_model.exists() and not portable_model.exists():
            portable_model.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(bundled_model, portable_model)
                write_debug_log("Linked bundled model into ASCII-safe runtime folder", source=str(bundled_model), target=str(portable_model))
            except OSError:
                shutil.copy2(bundled_model, portable_model)
                write_debug_log("Copied bundled model into ASCII-safe runtime folder", source=str(bundled_model), target=str(portable_model))

    def _request(self, path: str, payload: dict[str, Any] | None = None, timeout: int = 30) -> Any:
        url = f"{self.api_base}{path}"
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            write_debug_log(
                "Local AI API request failed",
                url=url,
                has_payload=payload is not None,
                error=str(exc),
                traceback=traceback.format_exc(),
            )
            raise

    def server_ready(self) -> bool:
        try:
            payload = self._request("/models", timeout=3)
            return bool(self._extract_model_ids(payload))
        except Exception:
            return False

    def _extract_model_ids(self, payload: Any) -> list[str]:
        if isinstance(payload, dict):
            items = payload.get("data")
            if isinstance(items, list):
                ids = [str(item.get("id", "")).strip() for item in items if isinstance(item, dict)]
                return [item for item in ids if item]
            models = payload.get("models")
            if isinstance(models, list):
                ids = [str(item.get("id") or item.get("model") or item.get("name") or "").strip() for item in models if isinstance(item, dict)]
                return [item for item in ids if item]
        return []

    def _tail_log(self, path: Path) -> str:
        if not path.exists():
            return ""
        try:
            return path.read_text(encoding="utf-8", errors="ignore")[-6000:]
        except Exception:
            return ""

    def _start_portable_server(self) -> None:
        server_binary = self.server_binary()
        if server_binary is None:
            raise RuntimeError("找不到内置 llama-server.exe。")
        model_file = self.server_model_file()
        if model_file is None:
            raise RuntimeError("找不到 Gemma E2B 模型文件。")

        stdout_log = self.server_stdout_log()
        stderr_log = self.server_stderr_log()
        stdout_log.parent.mkdir(parents=True, exist_ok=True)
        stdout_log.write_text("", encoding="utf-8")
        stderr_log.write_text("", encoding="utf-8")

        command = [
            str(server_binary),
            "--model",
            str(model_file),
            "--alias",
            AI_MODEL_NAME,
            "--host",
            "127.0.0.1",
            "--port",
            "1234",
            "--ctx-size",
            "4096",
            "--n-predict",
            "320",
            "--gpu-layers",
            "0",
            "--jinja",
            "--reasoning",
            "off",
            "--no-webui",
        ]
        env = os.environ.copy()
        env["PATH"] = str(server_binary.parent) + os.pathsep + env.get("PATH", "")
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        write_debug_log("Starting portable llama.cpp server", command=command, cwd=str(server_binary.parent))
        stdout_handle = stdout_log.open("w", encoding="utf-8", errors="ignore")
        stderr_handle = stderr_log.open("w", encoding="utf-8", errors="ignore")
        try:
            self.server_process = subprocess.Popen(
                command,
                cwd=str(server_binary.parent),
                stdout=stdout_handle,
                stderr=stderr_handle,
                stdin=subprocess.DEVNULL,
                text=True,
                creationflags=creationflags,
                env=env,
            )
            stdout_handle.close()
            stderr_handle.close()
        except Exception:
            stdout_handle.close()
            stderr_handle.close()
            raise

    def shutdown(self) -> None:
        process = self.server_process
        if process is None:
            return
        if process.poll() is None:
            write_debug_log("Stopping portable llama.cpp server", pid=process.pid)
            process.terminate()
            try:
                process.wait(timeout=5)
            except Exception:
                process.kill()
        self.server_process = None

    def ensure_server(self) -> None:
        if self.server_ready():
            write_debug_log("Local AI server already ready")
            return
        if self.server_process and self.server_process.poll() is not None:
            write_debug_log(
                "Portable llama.cpp server exited before ready",
                returncode=self.server_process.poll(),
                stdout_tail=self._tail_log(self.server_stdout_log()),
                stderr_tail=self._tail_log(self.server_stderr_log()),
            )
            self.server_process = None
        if self.server_process is None:
            self._start_portable_server()
        deadline = time.time() + 45
        while time.time() < deadline:
            if self.server_ready():
                write_debug_log("Local AI server became ready")
                return
            if self.server_process and self.server_process.poll() is not None:
                raise RuntimeError(
                    "内置 llama.cpp 服务启动后立即退出。\n"
                    f"stdout:\n{self._tail_log(self.server_stdout_log())}\n\n"
                    f"stderr:\n{self._tail_log(self.server_stderr_log())}"
                )
            time.sleep(0.8)
        raise RuntimeError(
            "内置 llama.cpp 服务未能在预期时间内启动。\n"
            f"stdout:\n{self._tail_log(self.server_stdout_log())}\n\n"
            f"stderr:\n{self._tail_log(self.server_stderr_log())}"
        )

    def ensure_model_loaded(self) -> None:
        self.ensure_server()
        model_payload = self._request("/models", timeout=5)
        model_ids = self._extract_model_ids(model_payload)
        write_debug_log("Local AI model list received", available_ids=model_ids)
        if not model_ids:
            raise RuntimeError("内置 llama.cpp 服务已启动，但没有发现可用模型。")
        if AI_MODEL_NAME in model_ids:
            self.model_id = AI_MODEL_NAME
            return
        self.model_id = model_ids[0]

    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.5, timeout: int = 180, max_tokens: int = 320) -> str:
        write_debug_log(
            "Starting Gemma chat request",
            system_prompt_chars=len(system_prompt),
            user_prompt_chars=len(user_prompt),
            temperature=temperature,
            timeout=timeout,
            max_tokens=max_tokens,
        )
        with self._lock:
            self.ensure_model_loaded()
        payload = {
            "model": self.model_id,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        data = self._request("/chat/completions", payload=payload, timeout=timeout)
        content = data["choices"][0]["message"]["content"].strip()
        write_debug_log("Gemma chat request finished", response_chars=len(content))
        return content

    def preflight(self) -> None:
        write_debug_log("Starting Gemma startup preflight")
        with self._lock:
            self.ensure_model_loaded()
        write_debug_log("Gemma startup preflight completed")

    def organize_question(self, raw_question: str) -> dict[str, Any]:
        system_prompt = (
            "你是周易占卜问题整理助手。"
            "请把用户原始问题整理成更适合起卦解读的版本，并输出 JSON。"
            '字段固定为 cleaned_question, topic, focus_points, divination_hint。'
            "focus_points 必须是数组，长度 2 到 4。"
            "不要展示思考过程。"
            "不要输出 JSON 以外的任何文字。"
        )
        reply = self.chat(system_prompt, raw_question, temperature=0.2, timeout=240, max_tokens=180)
        parsed = extract_json_block(reply)
        if not parsed:
            raise RuntimeError("AI 整理问题返回格式异常。")
        return parsed

    def interpret(self, question_block: str, reading_block: str) -> str:
        system_prompt = (
            "你是赛博算卦机里的本地占卜解读助手。"
            "请结合用户问题、本卦、动爻、动卦，给出简洁但有洞察的中文解读。"
            "要求分成四段：问题核心、当前局势、变化趋势、实际建议。"
            "不要展示思考过程。"
            "避免神神叨叨，语气清楚、有方向感。"
        )
        return self.chat(system_prompt, f"{question_block}\n\n{reading_block}", temperature=0.45, timeout=420, max_tokens=320)


def local_question_fallback(raw_question: str) -> dict[str, Any]:
    question = clean_text(raw_question) or "我现在最该关注什么？"
    short = question if len(question) <= 80 else question[:77] + "..."
    return {
        "cleaned_question": short,
        "topic": "综合",
        "focus_points": ["当前局势", "关键阻力", "接下来走势"],
        "divination_hint": "先看本卦定大势，再参考动爻与动卦判断变化。",
    }


def local_ai_interpretation(question_block: str, primary: dict[str, str], changed: dict[str, str], moving_text: str, has_moving: bool) -> str:
    changed_text = (
        f"变化趋势会转向「{changed['full_name']}」，代表{changed['white_text']} 具体行动上可参考：{changed['decision']}"
        if has_moving
        else "这次没有动爻，说明重点在于把眼前局势看清、把当前选择做稳。"
    )
    return (
        f"问题核心：{question_block}\n\n"
        f"当前局势：本卦是「{primary['full_name']} {primary['symbol']}」，白话是“{primary['white_text']}”。"
        f" 这表示你眼下最重要的是：{primary['decision']}\n\n"
        f"变化趋势：{moving_text}\n{changed_text}\n\n"
        f"实际建议：优先参考本卦中的决策与运势，再把动卦当成后续走向。"
        f" 如果你问的是现实选择，先做最稳的一步，再观察局面是否真的开始转向。"
    )


class CyberGuaApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(APP_TITLE)
        self.ui_scale = 1.0
        self._configure_adaptive_window()
        self.root.configure(bg=UI["app_bg"])
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        try:
            self.root.iconbitmap(resource_path("assets", "gua.ico"))
        except Exception:
            pass

        self.dataset = load_hexagram_dataset(resource_path("assets", "64gua ver 2.xlsx"))
        self.ai_service = LocalGemmaService()

        self.animation_job: str | None = None
        self.current_lines: list[LineResult] = []
        self.current_step = 0
        self.current_question = ""
        self.organized_question: dict[str, Any] | None = None
        self.pending_start_after_organize = False
        self.base_detail_text = ""
        self.ai_preflight_done = False
        self.ai_preflight_ok = False

        self.line_canvases: list[tk.Canvas] = []
        self.line_type_labels: list[tk.Label] = []
        self.line_desc_labels: list[tk.Label] = []
        self.line_frames: list[tk.Frame] = []

        self._build_ui()
        self._reset_display()
        self.root.after(250, self._set_initial_pane_positions)
        self.root.after(650, self.start_ai_preflight)

    def _on_close(self) -> None:
        try:
            self.ai_service.shutdown()
        finally:
            self.root.destroy()

    def _configure_adaptive_window(self) -> None:
        screen_width = max(self.root.winfo_screenwidth(), 1024)
        screen_height = max(self.root.winfo_screenheight(), 700)
        window_width = min(BASE_WINDOW_WIDTH, max(1024, screen_width - 80))
        window_height = min(BASE_WINDOW_HEIGHT, max(680, screen_height - 100))
        self.ui_scale = max(0.72, min(1.0, min(window_width / BASE_WINDOW_WIDTH, window_height / BASE_WINDOW_HEIGHT)))
        try:
            current_scaling = float(self.root.tk.call("tk", "scaling"))
            self.root.tk.call("tk", "scaling", max(0.9, current_scaling * self.ui_scale))
        except Exception:
            pass
        self.root.geometry(f"{window_width}x{window_height}")
        self.root.minsize(max(960, int(1120 * self.ui_scale)), max(620, int(760 * self.ui_scale)))

    def _s(self, value: int) -> int:
        return max(1, int(round(value * self.ui_scale)))

    def _font(self, size: int, weight: str | None = None, family: str = "Microsoft YaHei UI") -> tuple[Any, ...]:
        scaled_size = max(8, int(round(size * self.ui_scale)))
        if weight:
            return (family, scaled_size, weight)
        return (family, scaled_size)

    def _build_ui(self) -> None:
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        header = tk.Frame(self.root, bg=UI["header_bg"])
        header.grid(row=0, column=0, sticky="ew", padx=self._s(24), pady=(self._s(16), self._s(10)))
        header.grid_columnconfigure(0, weight=1)
        tk.Label(header, text=APP_TITLE, font=self._font(27, "bold"), bg=UI["header_bg"], fg=UI["text_primary"]).grid(row=0, column=0, sticky="w")
        tk.Label(header, text="输入问题 -> AI 整理 -> 六爻起卦 -> AI 结合卦象解读", font=self._font(11), bg=UI["header_bg"], fg=UI["accent_soft"]).grid(row=1, column=0, sticky="w", pady=(self._s(3), 0))
        self.time_label = tk.Label(header, text="", font=self._font(11, None, "Consolas"), bg=UI["header_bg"], fg=UI["accent_soft"])
        self.time_label.grid(row=0, column=1, rowspan=2, sticky="e")

        self.main_pane = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, sashwidth=self._s(9), sashrelief=tk.RAISED, bg=UI["border"], bd=0, opaqueresize=True)
        self.main_pane.grid(row=1, column=0, sticky="nsew", padx=self._s(24), pady=(0, self._s(22)))

        left_panel = tk.Frame(self.main_pane, bg=UI["panel_left"], highlightbackground=UI["border"], highlightthickness=1)
        self.main_pane.add(left_panel, minsize=self._s(430), width=self._s(600))
        left_panel.grid_columnconfigure(0, weight=1)
        left_panel.grid_rowconfigure(3, weight=1)

        question_frame = tk.Frame(left_panel, bg=UI["panel_left"])
        question_frame.grid(row=0, column=0, sticky="ew", padx=self._s(14), pady=(self._s(14), self._s(8)))
        question_frame.grid_columnconfigure(0, weight=1)
        tk.Label(question_frame, text="求卦问题", font=self._font(11, "bold"), bg=UI["panel_left"], fg=UI["text_primary"]).grid(row=0, column=0, sticky="w")
        self.question_text = tk.Text(question_frame, height=2 if self.ui_scale < 0.85 else 3, wrap="word", font=self._font(10), bg=UI["panel_deep"], fg=UI["text_primary"], relief="flat", padx=self._s(8), pady=self._s(6), insertbackground=UI["text_primary"])
        self.question_text.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(self._s(5), self._s(7)))
        self.organize_button = tk.Button(question_frame, text="先整理问题", command=self.organize_question_clicked, font=self._font(10, "bold"), bg=UI["button_secondary"], fg=UI["button_text_dark"], activebackground=UI["accent"], relief="flat", padx=self._s(12), pady=self._s(7))
        self.organize_button.grid(row=2, column=0, sticky="w")
        self.action_button = tk.Button(question_frame, text="整理问题并开始卜算", command=self.start_divination, font=self._font(10, "bold"), bg=UI["button_primary"], fg=UI["button_text_dark"], activebackground=UI["accent_soft"], relief="flat", padx=self._s(14), pady=self._s(7))
        self.action_button.grid(row=2, column=1, sticky="w", padx=(self._s(8), 0))
        self.diagnostic_button = tk.Button(question_frame, text="导出诊断包", command=self.export_diagnostics_clicked, font=self._font(9, "bold"), bg=UI["panel_soft"], fg=UI["text_primary"], activebackground=UI["border"], relief="flat", padx=self._s(10), pady=self._s(7))
        self.diagnostic_button.grid(row=2, column=2, sticky="w", padx=(self._s(8), 0))
        self.ai_status_label = tk.Label(question_frame, text=self.ai_service.status_summary(), font=self._font(9), bg=UI["panel_left"], fg=UI["success"], wraplength=self._s(560), justify="left")
        self.ai_status_label.grid(row=3, column=0, columnspan=3, sticky="w", pady=(self._s(7), 0))

        organized_frame = tk.Frame(left_panel, bg=UI["panel_left"])
        organized_frame.grid(row=1, column=0, sticky="ew", padx=self._s(14), pady=(0, self._s(8)))
        organized_frame.grid_columnconfigure(0, weight=1)
        tk.Label(organized_frame, text="AI 整理后的问题", font=self._font(10, "bold"), bg=UI["panel_left"], fg=UI["accent_soft"]).grid(row=0, column=0, sticky="w")
        self.organized_text = tk.Text(organized_frame, height=2 if self.ui_scale < 0.9 else 3, wrap="word", font=self._font(9), bg=UI["panel_deep"], fg=UI["text_secondary"], relief="flat", padx=self._s(8), pady=self._s(6), insertbackground=UI["text_primary"])
        self.organized_text.grid(row=1, column=0, sticky="ew", pady=(self._s(4), 0))
        self.organized_text.configure(state="disabled")

        control_row = tk.Frame(left_panel, bg=UI["panel_left"])
        control_row.grid(row=2, column=0, sticky="ew", padx=self._s(14), pady=(self._s(3), self._s(9)))
        control_row.grid_columnconfigure(0, weight=1)
        self.status_label = tk.Label(control_row, text="准备起卦。", font=self._font(12, "bold"), bg=UI["panel_left"], fg=UI["text_primary"])
        self.status_label.grid(row=0, column=0, sticky="w")

        self.hexagram_canvas = tk.Canvas(left_panel, width=self._s(420), height=self._s(214), bg=UI["canvas_bg"], highlightthickness=0)
        self.hexagram_canvas.grid(row=3, column=0, sticky="ew", padx=self._s(14), pady=(0, self._s(7)))

        lines_container = tk.Frame(left_panel, bg=UI["panel_left"])
        lines_container.grid(row=4, column=0, sticky="nsew", padx=self._s(14), pady=(0, self._s(14)))
        lines_container.grid_columnconfigure(1, weight=1)

        for index, line_name in enumerate(reversed(LINE_NAMES), start=1):
            frame = tk.Frame(lines_container, bg=UI["panel_mid"], highlightbackground=UI["border"], highlightthickness=1)
            frame.grid(row=index - 1, column=0, columnspan=3, sticky="ew", pady=self._s(1))
            frame.grid_columnconfigure(1, weight=1)
            frame.grid_columnconfigure(3, weight=1)
            self.line_frames.append(frame)

            tk.Label(frame, text=line_name, width=6, anchor="w", font=self._font(9, "bold"), bg=UI["panel_mid"], fg=UI["accent_soft"]).grid(row=0, column=0, padx=(self._s(10), self._s(5)), pady=self._s(4))
            canvas = tk.Canvas(frame, width=self._s(190), height=self._s(22), bg=UI["panel_mid"], highlightthickness=0)
            canvas.grid(row=0, column=1, padx=self._s(3), pady=self._s(3), sticky="w")
            self.line_canvases.append(canvas)

            type_label = tk.Label(frame, text="待生成", width=8, anchor="w", font=self._font(9, "bold"), bg=UI["panel_mid"], fg=UI["text_primary"])
            type_label.grid(row=0, column=2, padx=(self._s(3), self._s(6)), sticky="w")
            self.line_type_labels.append(type_label)

            desc_label = tk.Label(frame, text="", anchor="w", font=self._font(8), bg=UI["panel_mid"], fg=UI["text_muted"])
            desc_label.grid(row=0, column=3, padx=(self._s(3), self._s(8)), pady=self._s(3), sticky="w")
            self.line_desc_labels.append(desc_label)

        right_panel = tk.Frame(self.main_pane, bg=UI["panel_right"], highlightbackground=UI["border"], highlightthickness=1)
        self.main_pane.add(right_panel, minsize=self._s(520), width=self._s(840))
        right_panel.grid_columnconfigure(0, weight=1)
        right_panel.grid_rowconfigure(1, weight=1)

        summary_row = tk.Frame(right_panel, bg=UI["panel_right"])
        summary_row.grid(row=0, column=0, sticky="ew", padx=self._s(16), pady=(self._s(14), self._s(10)))
        summary_row.grid_columnconfigure(0, weight=1)
        summary_row.grid_columnconfigure(1, weight=1)
        self.primary_card = self._create_summary_card(summary_row, "本卦", 0)
        self.changed_card = self._create_summary_card(summary_row, "之卦 / 动卦", 1)

        self.right_pane = tk.PanedWindow(right_panel, orient=tk.VERTICAL, sashwidth=self._s(8), sashrelief=tk.RAISED, bg=UI["border"], bd=0, opaqueresize=True)
        self.right_pane.grid(row=1, column=0, sticky="nsew", padx=self._s(16), pady=(0, self._s(16)))

        detail_frame = tk.Frame(self.right_pane, bg=UI["panel_deep"])
        detail_frame.grid_columnconfigure(0, weight=1)
        detail_frame.grid_rowconfigure(1, weight=1)
        self.right_pane.add(detail_frame, minsize=self._s(120), height=self._s(220))
        tk.Label(detail_frame, text="卦象结果（可拖动分隔线调整高度）", font=self._font(11, "bold"), bg=UI["panel_deep"], fg=UI["text_primary"]).grid(row=0, column=0, sticky="w", padx=self._s(12), pady=(self._s(8), self._s(4)))
        self.detail_text = tk.Text(detail_frame, wrap="word", font=self._font(10), bg=UI["panel_deep"], fg=UI["text_primary"], relief="flat", padx=self._s(12), pady=self._s(10), insertbackground=UI["text_primary"])
        self.detail_text.grid(row=1, column=0, sticky="nsew")
        detail_scroll = tk.Scrollbar(detail_frame, command=self.detail_text.yview)
        detail_scroll.grid(row=1, column=1, sticky="ns")
        self.detail_text.configure(yscrollcommand=detail_scroll.set, state="disabled")

        ai_frame = tk.Frame(self.right_pane, bg=UI["panel_deep"])
        ai_frame.grid_columnconfigure(0, weight=1)
        ai_frame.grid_rowconfigure(1, weight=1)
        self.right_pane.add(ai_frame, minsize=self._s(180), height=self._s(340))
        tk.Label(ai_frame, text="AI 诸葛亮分析（默认给更多空间）", font=self._font(11, "bold"), bg=UI["panel_deep"], fg=UI["text_primary"]).grid(row=0, column=0, sticky="w", padx=self._s(12), pady=(self._s(8), self._s(4)))
        self.ai_text = tk.Text(ai_frame, wrap="word", font=self._font(10), bg=UI["panel_deep"], fg=UI["text_primary"], relief="flat", padx=self._s(12), pady=self._s(10), insertbackground=UI["text_primary"])
        self.ai_text.grid(row=1, column=0, sticky="nsew")
        ai_scroll = tk.Scrollbar(ai_frame, command=self.ai_text.yview)
        ai_scroll.grid(row=1, column=1, sticky="ns")
        self.ai_text.configure(yscrollcommand=ai_scroll.set, state="disabled")

        history_frame = tk.Frame(self.right_pane, bg=UI["panel_deep"])
        history_frame.grid_columnconfigure(0, weight=1)
        history_frame.grid_rowconfigure(1, weight=1)
        self.right_pane.add(history_frame, minsize=self._s(56), height=self._s(86))
        tk.Label(history_frame, text="运算日志", font=self._font(10, "bold"), bg=UI["panel_deep"], fg=UI["text_primary"]).grid(row=0, column=0, sticky="w", padx=self._s(12), pady=(self._s(6), self._s(2)))
        self.history_list = tk.Listbox(history_frame, bg=UI["canvas_bg"], fg=UI["history"], font=self._font(9, None, "Consolas"), relief="flat", borderwidth=0, highlightthickness=0)
        self.history_list.grid(row=1, column=0, sticky="nsew", padx=self._s(12), pady=(0, self._s(6)))
        history_scroll = tk.Scrollbar(history_frame, command=self.history_list.yview)
        history_scroll.grid(row=1, column=1, sticky="ns", pady=(0, self._s(6)))
        self.history_list.configure(yscrollcommand=history_scroll.set)

    def _create_summary_card(self, parent: tk.Widget, title: str, column: int) -> dict[str, tk.Label]:
        frame = tk.Frame(parent, bg=UI["panel_deep"], highlightbackground=UI["border"], highlightthickness=1)
        frame.grid(row=0, column=column, sticky="nsew", padx=(0, 8) if column == 0 else (8, 0))
        title_label = tk.Label(frame, text=title, font=self._font(9, "bold"), bg=UI["panel_deep"], fg=UI["accent_soft"])
        title_label.pack(anchor="w", padx=self._s(12), pady=(self._s(10), self._s(3)))
        symbol = tk.Label(frame, text="·", font=self._font(32, None, "Segoe UI Symbol"), bg=UI["panel_deep"], fg=UI["text_primary"])
        symbol.pack(anchor="w", padx=self._s(12))
        name = tk.Label(frame, text="等待起卦", font=self._font(13, "bold"), bg=UI["panel_deep"], fg=UI["text_primary"])
        name.pack(anchor="w", padx=self._s(12), pady=(self._s(1), self._s(1)))
        meta = tk.Label(frame, text="", font=self._font(9), bg=UI["panel_deep"], fg=UI["text_muted"])
        meta.pack(anchor="w", padx=self._s(12), pady=(0, self._s(10)))
        return {"frame": frame, "title": title_label, "symbol": symbol, "name": name, "meta": meta}

    def export_diagnostics_clicked(self) -> None:
        snapshot = {
            "question": self.question_text.get("1.0", tk.END).strip(),
            "organized_question": self.organized_text.get("1.0", tk.END).strip(),
            "result_text": self.detail_text.get("1.0", tk.END).strip(),
            "ai_text": self.ai_text.get("1.0", tk.END).strip(),
            "ai_status": self.ai_status_label.cget("text"),
            "status": self.status_label.cget("text"),
            "history": [self.history_list.get(index) for index in range(self.history_list.size())],
        }
        self.diagnostic_button.configure(state="disabled", text="导出中…")
        self.ai_status_label.configure(text="正在导出 AI 诊断包，请稍等。", fg=UI["warning"])
        write_debug_log("Diagnostics export requested from UI", ui_snapshot=snapshot)
        threading.Thread(target=self._export_diagnostics_worker, args=(snapshot,), daemon=True).start()

    def _export_diagnostics_worker(self, snapshot: dict[str, Any]) -> None:
        try:
            timestamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
            zip_name = f"AI诊断包_{timestamp}.zip"
            candidates = [script_dir() / zip_name, log_dir().parent / zip_name]
            target_zip: Path | None = None
            for candidate in candidates:
                try:
                    candidate.parent.mkdir(parents=True, exist_ok=True)
                    with zipfile.ZipFile(candidate, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
                        diagnostics = self.ai_service.diagnostics(include_runtime_commands=True)
                        archive.writestr("diagnostic.json", json.dumps(diagnostics, ensure_ascii=False, indent=2, default=str))
                        archive.writestr("screen_snapshot.txt", self._format_screen_snapshot(snapshot))
                        archive.writestr(
                            "发给开发者.txt",
                            "请把这个 zip 发给开发者。\n"
                            "里面包含 AI 启动诊断、llama.cpp 服务输出、界面状态与 ai_debug.log。\n"
                            "不包含 Gemma 模型文件。\n",
                        )
                        current_log_dir = log_dir()
                        for log_file in current_log_dir.glob("*.log"):
                            if log_file.resolve() != candidate.resolve():
                                archive.write(log_file, f"logs/{log_file.name}")
                    target_zip = candidate
                    break
                except Exception:
                    write_debug_log(
                        "Failed to write diagnostics zip candidate",
                        candidate=str(candidate),
                        error=traceback.format_exc(),
                    )
                    continue
            if target_zip is None:
                raise RuntimeError("无法写入诊断包。")
            write_debug_log("Diagnostics export completed", zip_path=str(target_zip))
            self.root.after(0, lambda: self._on_diagnostics_exported(target_zip))
        except Exception as exc:
            write_debug_log("Diagnostics export failed", error=str(exc), traceback=traceback.format_exc())
            self.root.after(0, lambda: self._on_diagnostics_export_failed(str(exc)))

    def _format_screen_snapshot(self, snapshot: dict[str, Any]) -> str:
        return (
            f"应用：{APP_TITLE}\n"
            f"导出时间：{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"【AI 状态】\n{snapshot.get('ai_status', '')}\n\n"
            f"【界面状态】\n{snapshot.get('status', '')}\n\n"
            f"【用户问题】\n{snapshot.get('question', '')}\n\n"
            f"【整理后的问题】\n{snapshot.get('organized_question', '')}\n\n"
            f"【卦象结果】\n{snapshot.get('result_text', '')}\n\n"
            f"【AI 分析区内容】\n{snapshot.get('ai_text', '')}\n\n"
            f"【运算日志】\n" + "\n".join(str(item) for item in snapshot.get("history", []))
        )

    def _on_diagnostics_exported(self, path: Path) -> None:
        self.diagnostic_button.configure(state="normal", text="导出诊断包")
        self.ai_status_label.configure(text=f"诊断包已导出：{path}", fg=UI["success"])
        messagebox.showinfo("诊断包已导出", f"请让朋友把这个文件发回来：\n{path}")

    def _on_diagnostics_export_failed(self, message: str) -> None:
        self.diagnostic_button.configure(state="normal", text="导出诊断包")
        self.ai_status_label.configure(text=f"诊断包导出失败：{message}", fg=UI["danger"])
        messagebox.showerror("诊断包导出失败", message)

    def _set_initial_pane_positions(self) -> None:
        try:
            total_width = self.main_pane.winfo_width()
            if total_width > 10:
                left_width = max(self._s(440), min(self._s(640), int(total_width * 0.38)))
                self.main_pane.sash_place(0, left_width, 0)
            total_height = self.right_pane.winfo_height()
            if total_height > 10:
                detail_height = max(self._s(130), int(total_height * 0.28))
                ai_height_end = max(detail_height + self._s(220), int(total_height * 0.86))
                self.right_pane.sash_place(0, 0, detail_height)
                self.right_pane.sash_place(1, 0, ai_height_end)
        except Exception as exc:
            write_debug_log("Failed to set initial pane positions", error=str(exc), traceback=traceback.format_exc())

    def start_ai_preflight(self) -> None:
        if self.ai_preflight_done:
            return
        self.ai_status_label.configure(text="Gemma 4 E2B 正在后台预热检查；如果不能运行会直接提示。", fg=UI["warning"])
        threading.Thread(target=self._ai_preflight_worker, daemon=True).start()

    def _ai_preflight_worker(self) -> None:
        try:
            self.ai_service.preflight()
            self.ai_preflight_done = True
            self.ai_preflight_ok = True
            self.root.after(0, lambda: self.ai_status_label.configure(text="Gemma 4 E2B 已后台就绪，可以进行 AI 整理与解读。", fg=UI["success"]))
        except Exception as exc:
            self.ai_preflight_done = True
            self.ai_preflight_ok = False
            write_debug_log(
                "Gemma startup preflight failed",
                error=str(exc),
                traceback=traceback.format_exc(),
                diagnostics=self.ai_service.diagnostics(include_runtime_commands=False),
            )
            short_error = clean_text(str(exc))
            if len(short_error) > 120:
                short_error = short_error[:117] + "..."
            self.root.after(0, lambda: self.ai_status_label.configure(text=f"Gemma 启动检查失败：{short_error}。可点「导出诊断包」。", fg=UI["danger"]))

    def _reset_display(self) -> None:
        self.time_label.configure(text=dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.status_label.configure(text="准备起卦。")
        self._update_summary_card(self.primary_card, None)
        self._update_summary_card(self.changed_card, None)
        self._set_detail_text("输入你想问的问题，AI 会先帮你整理，再进行六爻起卦与卦后解读。")
        self._set_ai_text("AI 诸葛亮会在起卦完成后，结合你的问题、本卦、动爻与之卦给出分析。")
        self._set_organized_text("尚未整理问题。")
        self._clear_line_rows()
        self._redraw_hexagram([])

    def _set_organized_text(self, content: str) -> None:
        self.organized_text.configure(state="normal")
        self.organized_text.delete("1.0", tk.END)
        self.organized_text.insert(tk.END, content.strip())
        self.organized_text.configure(state="disabled")

    def _set_detail_text(self, content: str) -> None:
        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", tk.END)
        self.detail_text.insert(tk.END, content.strip())
        self.detail_text.configure(state="disabled")

    def _set_ai_text(self, content: str) -> None:
        self.ai_text.configure(state="normal")
        self.ai_text.delete("1.0", tk.END)
        self.ai_text.insert(tk.END, content.strip())
        self.ai_text.configure(state="disabled")

    def _clear_line_rows(self) -> None:
        for frame, canvas, type_label, desc_label in zip(self.line_frames, self.line_canvases, self.line_type_labels, self.line_desc_labels):
            frame.configure(bg=UI["panel_mid"])
            for widget in frame.winfo_children():
                widget.configure(bg=UI["panel_mid"])
            canvas.delete("all")
            type_label.configure(text="待生成", fg=UI["text_primary"])
            desc_label.configure(text="", fg=UI["text_muted"])

    def _update_summary_card(self, card: dict[str, tk.Label], gua: dict[str, str] | None) -> None:
        if gua is None:
            card["frame"].configure(bg=UI["panel_deep"])
            for label in card.values():
                if isinstance(label, tk.Label):
                    label.configure(bg=UI["panel_deep"])
            card["symbol"].configure(text="·", fg=UI["text_primary"])
            card["name"].configure(text="等待起卦", fg=UI["text_primary"])
            card["meta"].configure(text="", fg=UI["text_muted"])
            return

        theme = LUCK_THEME.get(gua["luck"], LUCK_THEME["平"])
        card["frame"].configure(bg=theme["panel"])
        for label in card.values():
            if isinstance(label, tk.Label):
                label.configure(bg=theme["panel"])
        card["symbol"].configure(text=gua["symbol"], fg=theme["accent"])
        card["name"].configure(text=f"{gua['full_name']} · {gua['luck']}", fg=UI["text_primary"])
        card["meta"].configure(text=f"五行：{gua['element']}  |  方位：{gua['direction']}  |  上卦：{gua['upper_trigram']}  下卦：{gua['lower_trigram']}", fg=UI["text_secondary"])

    def organize_question_clicked(self) -> None:
        if self.animation_job is not None:
            return
        raw_question = clean_text(self.question_text.get("1.0", tk.END))
        if not raw_question:
            messagebox.showinfo("需要问题", "请先输入你想问的问题。")
            return
        self.current_question = raw_question
        self.organize_button.configure(state="disabled", text="整理中…")
        self.action_button.configure(state="disabled")
        self.ai_status_label.configure(text="Gemma 正在整理问题…如果本地模型尚未就绪，会自动退回规则整理。", fg=UI["warning"])
        threading.Thread(target=self._organize_question_worker, daemon=True).start()

    def _organize_question_worker(self) -> None:
        try:
            try:
                organized = self.ai_service.organize_question(self.current_question)
                status, color = "Gemma 已完成问题整理。", UI["success"]
            except Exception as exc:
                write_debug_log(
                    "Gemma question organization failed; using rule fallback",
                    error=str(exc),
                    traceback=traceback.format_exc(),
                )
                organized = local_question_fallback(self.current_question)
                status, color = "Gemma 当前不可用，已使用规则版问题整理。可点「导出诊断包」查看原因。", UI["warning"]
            self.root.after(0, lambda: self._on_organized_question_ready(organized, status, color))
        except Exception as exc:
            write_debug_log(
                "Question organization worker failed",
                error=str(exc),
                traceback=traceback.format_exc(),
            )
            self.root.after(0, lambda: self._on_organize_failed(str(exc)))

    def _on_organized_question_ready(self, organized: dict[str, Any], status: str, color: str) -> None:
        self.organized_question = organized
        focus_points = organized.get("focus_points", [])
        if not isinstance(focus_points, list):
            focus_points = []
        content = (
            f"整理后问题：{organized.get('cleaned_question', '')}\n"
            f"主题：{organized.get('topic', '')}\n"
            f"焦点：{' / '.join(str(item) for item in focus_points)}\n"
            f"起卦提示：{organized.get('divination_hint', '')}"
        )
        self._set_organized_text(content)
        self.ai_status_label.configure(text=status, fg=color)
        self.organize_button.configure(state="normal", text="重新整理问题")
        self.action_button.configure(state="normal")
        if self.pending_start_after_organize:
            self.pending_start_after_organize = False
            self._begin_divination()

    def _on_organize_failed(self, message: str) -> None:
        self.organize_button.configure(state="normal", text="先整理问题")
        self.action_button.configure(state="normal")
        self.ai_status_label.configure(text=f"问题整理失败：{message}", fg=UI["danger"])
        self.pending_start_after_organize = False

    def start_divination(self) -> None:
        if self.animation_job is not None:
            return
        raw_question = clean_text(self.question_text.get("1.0", tk.END))
        if not raw_question:
            messagebox.showinfo("需要问题", "请先输入你想问的问题。")
            return
        self.current_question = raw_question
        if self.organized_question is None:
            self.pending_start_after_organize = True
            self.organize_question_clicked()
            return
        self._begin_divination()

    def _begin_divination(self) -> None:
        self.time_label.configure(text=dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.current_lines = [cast_line(position) for position in range(1, 7)]
        self.current_step = 0
        self.action_button.configure(state="disabled", text="卜算中…")
        self.organize_button.configure(state="disabled")
        self.status_label.configure(text="卦盘启动中，准备显出初爻。")
        self._clear_line_rows()
        self._update_summary_card(self.primary_card, None)
        self._update_summary_card(self.changed_card, None)
        self._set_detail_text("六爻正在生成，请等待每一爻依次显象。")
        self._set_ai_text("等待卦象生成后开始分析。")
        self._redraw_hexagram([])
        self._animate_next_line()

    def _animate_next_line(self) -> None:
        if self.current_step >= len(self.current_lines):
            self.animation_job = self.root.after(500, self._finalize_divination)
            return
        line = self.current_lines[self.current_step]
        self._render_line_step(line)
        self._redraw_hexagram(self.current_lines[: self.current_step + 1])
        self.status_label.configure(text=f"{line.display_name}显象：{line.label}。")
        self.current_step += 1
        self.animation_job = self.root.after(620, self._animate_next_line)

    def _render_line_step(self, line: LineResult) -> None:
        reverse_index = 6 - line.position
        frame = self.line_frames[reverse_index]
        canvas = self.line_canvases[reverse_index]
        type_label = self.line_type_labels[reverse_index]
        desc_label = self.line_desc_labels[reverse_index]
        frame.configure(bg=UI["panel_soft"])
        for widget in frame.winfo_children():
            widget.configure(bg=UI["panel_soft"])
        canvas.configure(bg=UI["panel_soft"])
        self._draw_line(canvas, line, max(canvas.winfo_width(), self._s(190)), max(canvas.winfo_height(), self._s(22)))
        type_label.configure(text=f"{line.label} {line.marker}".strip(), fg=line.line_color)
        desc_label.configure(text=line.description, fg=UI["text_secondary"])

    def _draw_line(self, canvas: tk.Canvas, line: LineResult, width: int, height: int) -> None:
        canvas.delete("all")
        y = height // 2
        margin = self._s(14)
        gap = self._s(34)
        mid = width // 2
        if line.is_yang:
            canvas.create_line(margin, y, width - margin, y, fill=line.line_color, width=self._s(9), capstyle=tk.ROUND)
        else:
            canvas.create_line(margin, y, mid - gap // 2, y, fill=line.line_color, width=self._s(9), capstyle=tk.ROUND)
            canvas.create_line(mid + gap // 2, y, width - margin, y, fill=line.line_color, width=self._s(9), capstyle=tk.ROUND)
        if line.marker:
            canvas.create_text(width - self._s(12), y, text=line.marker, font=self._font(13, "bold"), fill=UI["text_primary"])

    def _redraw_hexagram(self, revealed_lines: list[LineResult]) -> None:
        self.hexagram_canvas.delete("all")
        width = max(self.hexagram_canvas.winfo_width(), self._s(420))
        height = max(self.hexagram_canvas.winfo_height(), self._s(214))
        self.hexagram_canvas.create_rectangle(0, 0, width, height, fill=UI["canvas_bg"], outline="")
        self.hexagram_canvas.create_text(self._s(20), self._s(16), text="六爻显象", fill=UI["accent_soft"], anchor="w", font=self._font(10, "bold"))
        for row in range(6):
            y = height - self._s(24) - row * self._s(29)
            self.hexagram_canvas.create_line(self._s(64), y, width - self._s(64), y, fill=UI["border"], width=1)
        for line in revealed_lines:
            y = height - self._s(24) - (line.position - 1) * self._s(29)
            self._draw_hexagram_line(y, line, width)
        if not revealed_lines:
            self.hexagram_canvas.create_text(width // 2, height // 2 + self._s(8), text="整理问题后开始卜算\n从初爻到上爻逐步生成", fill=UI["text_soft"], font=self._font(15, "bold"), justify="center")

    def _draw_hexagram_line(self, y: int, line: LineResult, width: int) -> None:
        left = max(self._s(96), int(width * 0.25))
        right = min(width - self._s(96), int(width * 0.75))
        gap = self._s(42)
        mid = (left + right) // 2
        if line.is_yang:
            self.hexagram_canvas.create_line(left, y, right, y, fill=line.line_color, width=self._s(11), capstyle=tk.ROUND)
        else:
            self.hexagram_canvas.create_line(left, y, mid - gap // 2, y, fill=line.line_color, width=self._s(11), capstyle=tk.ROUND)
            self.hexagram_canvas.create_line(mid + gap // 2, y, right, y, fill=line.line_color, width=self._s(11), capstyle=tk.ROUND)
        self.hexagram_canvas.create_text(self._s(66), y, text=LINE_NAMES[line.position - 1], fill=UI["text_secondary"], font=self._font(9, "bold"))
        self.hexagram_canvas.create_text(width - self._s(66), y, text=line.marker if line.marker else line.label, fill=UI["text_primary"], font=self._font(10, "bold"))

    def _finalize_divination(self) -> None:
        self.animation_job = None
        primary = resolve_hexagram(self.current_lines, self.dataset, changed=False)
        changed = resolve_hexagram(self.current_lines, self.dataset, changed=True)
        has_moving = any(line.is_moving for line in self.current_lines)

        self._update_summary_card(self.primary_card, primary)
        if has_moving:
            self._update_summary_card(self.changed_card, changed)
        else:
            self._update_summary_card(self.changed_card, None)
            self.changed_card["name"].configure(text="本次无动卦")

        self.status_label.configure(text=f"本卦已成：{primary['full_name']}。")
        self.action_button.configure(state="normal", text="再卜一卦")
        self.organize_button.configure(state="normal", text="重新整理问题")

        moving_block = moving_line_summary(self.current_lines, changed if has_moving else None)
        self.base_detail_text = self._compose_detail(primary, changed, has_moving, moving_block)
        self._set_detail_text(self.base_detail_text)
        self._set_ai_text("AI 诸葛亮正在结合问题与卦象分析中…")
        self._log_history(primary, changed, has_moving)
        threading.Thread(target=self._interpret_reading_worker, args=(primary, changed, has_moving, moving_block), daemon=True).start()

    def _compose_detail(self, primary: dict[str, str], changed: dict[str, str], has_moving: bool, moving_block: str) -> str:
        question_line = self.organized_question.get("cleaned_question") if self.organized_question else self.current_question
        focus_points = self.organized_question.get("focus_points", []) if self.organized_question else []
        line_texts = []
        for line in self.current_lines:
            marker = f" {line.marker}" if line.marker else ""
            line_texts.append(f"{line.display_name}：{line.label}{marker}（点数 {line.total}）  {line.description}")
        question_block = f"【你问的问题】{question_line}\n【聚焦点】{' / '.join(str(item) for item in focus_points) if focus_points else '当前问题整体走势'}"
        changed_section = (
            f"【之卦 / 动卦】{changed['full_name']} {changed['symbol']} · {changed['luck']}\n白话：{changed['white_text']}\n走势提示：{changed['decision']}\n运势延伸：{changed['fortune']}"
            if has_moving
            else "【之卦 / 动卦】本次没有动爻，暂不转卦。"
        )
        return (
            f"【起卦时间】{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"{question_block}\n\n"
            f"【六爻结果】\n" + "\n".join(line_texts) + "\n\n"
            f"【本卦】{primary['full_name']} {primary['symbol']} · {primary['luck']}\n卦辞：{primary['text']}\n白话：{primary['white_text']}\n赛博决策：{primary['decision']}\n电竞：{primary['esports']}\n财经：{primary['finance']}\n运势：{primary['fortune']}\n人际：{primary['relationship']}\n健康：{primary['health']}\n方位：{primary['direction']}\n\n"
            f"【动爻判读】\n{moving_block}\n\n"
            f"{changed_section}"
        )

    def _interpret_reading_worker(self, primary: dict[str, str], changed: dict[str, str], has_moving: bool, moving_block: str) -> None:
        organized_question = self.organized_question or local_question_fallback(self.current_question)
        question_block = (
            f"原始问题：{self.current_question}\n"
            f"整理后问题：{organized_question.get('cleaned_question', '')}\n"
            f"主题：{organized_question.get('topic', '')}\n"
            f"焦点：{' / '.join(str(item) for item in organized_question.get('focus_points', []))}"
        )
        try:
            interpretation = self.ai_service.interpret(question_block, self.base_detail_text)
            status, color = "Gemma 已完成卦后解读。", UI["success"]
        except Exception as exc:
            write_debug_log(
                "Gemma interpretation failed; using rule fallback",
                error=str(exc),
                traceback=traceback.format_exc(),
                question_block=question_block,
            )
            interpretation = local_ai_interpretation(question_block, primary, changed, moving_block, has_moving)
            status, color = "Gemma 当前不可用，已使用规则版卦后解读。可点「导出诊断包」查看原因。", UI["warning"]
        self.root.after(0, lambda: self._on_interpretation_ready(interpretation, status, color))

    def _on_interpretation_ready(self, interpretation: str, status: str, color: str) -> None:
        self.ai_status_label.configure(text=status, fg=color)
        self._set_ai_text(interpretation.strip())

    def _log_history(self, primary: dict[str, str], changed: dict[str, str], has_moving: bool) -> None:
        timestamp = dt.datetime.now().strftime("%H:%M:%S")
        question = (self.organized_question or {}).get("cleaned_question", self.current_question)
        question = clean_text(question)
        if len(question) > 22:
            question = question[:22] + "..."
        changed_text = f" -> {changed['name']}" if has_moving else ""
        moving_count = sum(1 for line in self.current_lines if line.is_moving)
        self.history_list.insert(0, f"[{timestamp}] {primary['name']} | {moving_count}动{changed_text} | {question}")
        if self.history_list.size() > 120:
            self.history_list.delete(120, tk.END)


def main() -> None:
    root = tk.Tk()
    CyberGuaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
