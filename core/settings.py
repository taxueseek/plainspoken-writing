"""行为开关 —— 加法门控与语言选择。

去 AI 味默认只做减法。何时允许「加法」（按参考文章或指定文风调整表达），
以及按哪种语言的规则跑，都由这里决定。固定路径存一份，升级、重装都不丢：

    ~/.config/plainspoken/settings.md

格式（markdown 行，与 user-patterns.md 同一套写法）：

    - 加法: gated     # gated（默认）有参考文章或指定文风时才允许加法；off 永不加法
    - 语言: auto      # auto（默认）按正文 CJK 占比判断；zh / en 强制指定

设计约定沿用 user_patterns：路径可用环境变量覆盖，文件缺失或坏值一律回落默认，
绝不抛异常 —— 设置坏了不该让整个技能停摆。
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Optional


ENV_OVERRIDE = "PLAINSPOKEN_SETTINGS"
DEFAULT_DIR = Path.home() / ".config" / "plainspoken"
DEFAULT_NAME = "settings.md"

ADDITION_MODES = ("gated", "off")
LANGUAGE_MODES = ("auto", "zh", "en")

DEFAULTS = {"addition": "gated", "language": "auto"}

# 「加法」只在有参考文章或指定文风时成立；off 是硬门，不看条件。
_ADDITION_KEYS = ("加法", "addition")
_LANGUAGE_KEYS = ("语言", "language")

_LINE_RE = re.compile(r"^[-*]\s*([^:：]+)\s*[:：]\s*(.+?)\s*$")

# 语言判定：CJK 占比达到这个比例就算中文。中文正文常夹英文术语，
# 纯多数表决会把它误判成英文，所以门槛偏向中文。
CJK_RATIO_THRESHOLD = 0.3
_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_LATIN_RE = re.compile(r"[A-Za-z]")


def settings_path(env: Optional[dict] = None) -> Path:
    """设置路径：环境变量 PLAINSPOKEN_SETTINGS 优先，否则固定路径。"""
    value = (env or os.environ).get(ENV_OVERRIDE, "").strip()
    if value:
        return Path(value).expanduser()
    return DEFAULT_DIR / DEFAULT_NAME


def _canonical(key: str) -> Optional[str]:
    k = key.strip().lower()
    if k in _ADDITION_KEYS:
        return "addition"
    if k in _LANGUAGE_KEYS:
        return "language"
    return None


def load_settings(path: Optional[Path] = None, env: Optional[dict] = None) -> dict:
    """读设置。返回 dict（path / addition / language / loaded / warnings）。

    无法识别的键、越界的值都记进 warnings 并回落默认，不抛异常。
    """
    resolved = path or settings_path(env)
    result = {
        "path": str(resolved),
        "addition": DEFAULTS["addition"],
        "language": DEFAULTS["language"],
        "loaded": False,
        "warnings": [],
    }
    try:
        content = resolved.read_text(encoding="utf-8")
    except OSError:
        return result

    allowed = {"addition": ADDITION_MODES, "language": LANGUAGE_MODES}
    for raw_line in content.splitlines():
        match = _LINE_RE.match(raw_line.strip())
        if not match:
            continue
        field = _canonical(match.group(1))
        value = match.group(2).strip().strip("`'\"").lower()
        if field is None:
            result["warnings"].append(f"未识别的设置项：{match.group(1).strip()}")
            continue
        # 行尾注释（# 之后）不算值
        value = value.split("#", 1)[0].strip()
        if value not in allowed[field]:
            result["warnings"].append(
                f"{field} 的值「{value}」不在 {allowed[field]} 中，已回落 {DEFAULTS[field]}"
            )
            continue
        result[field] = value
        result["loaded"] = True
    return result


def detect_language(text: str) -> str:
    """按正文字符构成判断语言：cjk 占比 ≥ 30% 判 zh，否则 en。

    两种字符都没有（纯数字、纯符号）时回落 zh —— 中文优先。
    """
    cjk = len(_CJK_RE.findall(text or ""))
    latin = len(_LATIN_RE.findall(text or ""))
    if cjk + latin == 0:
        return "zh"
    return "zh" if cjk >= CJK_RATIO_THRESHOLD * (cjk + latin) else "en"


def resolve_language(setting: str, text: str) -> str:
    """把语言设置落成 `zh` / `en`：auto 时看正文，显式指定则照办。"""
    mode = (setting or DEFAULTS["language"]).strip().lower()
    if mode in ("zh", "en"):
        return mode
    return detect_language(text)


def addition_enabled(
    setting: str,
    has_reference: bool = False,
    has_style: bool = False,
) -> bool:
    """加法是否启用。

    gated（默认）：有参考文章或指定了文风才启用。
    off：硬门，任何情况都不加法。
    """
    if (setting or DEFAULTS["addition"]).strip().lower() == "off":
        return False
    return bool(has_reference or has_style)
