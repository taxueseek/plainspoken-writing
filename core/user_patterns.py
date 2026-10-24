"""用户词表 —— 去 AI 味标准的个人化豁免与追加。

去 AI 味的判据高度个人化：同一个词，有人当套话，有人当口头禅。
固定路径存一份用户词表（升级、重装都不丢）：

    ~/.config/plainspoken/user-patterns.md

格式（markdown 行，逗号或顿号分隔多个词）：

    - 放行: 可能, 也许        # 检测时豁免，不再算 AI 味
    - 新增: 赋能, 抓手        # 用户自报的行业套话，检测时追加提示

放行在 Detector.analyze 内部于浓度计算前生效，保证报告自洽。
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Optional

from .compose import ComposeIssue

ENV_OVERRIDE = "PLAINSPOKEN_PATTERNS"
DEFAULT_DIR = Path.home() / ".config" / "plainspoken"
DEFAULT_NAME = "user-patterns.md"

_LINE_RE = re.compile(r"^[-*]\s*(放行|新增)\s*[:：]\s*(.+)$")
_SPLIT_RE = re.compile(r"[,，、;；/]+")


def patterns_path(env: Optional[dict] = None) -> Path:
    """词表路径：环境变量 PLAINSPOKEN_PATTERNS 优先，否则固定路径。"""
    value = (env or os.environ).get(ENV_OVERRIDE, "").strip()
    if value:
        return Path(value).expanduser()
    return DEFAULT_DIR / DEFAULT_NAME


def load_user_patterns(path: Optional[Path] = None, env: Optional[dict] = None) -> dict:
    """读用户词表。文件缺失或格式坏都返回空表，绝不抛异常。"""
    resolved = path or patterns_path(env)
    result = {"path": str(resolved), "allow": [], "extra": [], "loaded": False}
    try:
        content = resolved.read_text(encoding="utf-8")
    except OSError:
        return result
    for line in content.splitlines():
        match = _LINE_RE.match(line.strip())
        if not match:
            continue
        kind, raw = match.group(1), match.group(2)
        words = [w.strip() for w in _SPLIT_RE.split(raw) if w.strip()]
        key = "allow" if kind == "放行" else "extra"
        for word in words:
            if word not in result[key]:
                result[key].append(word)
    result["loaded"] = bool(result["allow"] or result["extra"])
    return result


def scan_extra(text: str, extra: list[str]) -> list[ComposeIssue]:
    """用户自报套话扫描：命中即提示，不进 25 维浓度（那是通用标准的领域）。"""
    issues: list[ComposeIssue] = []
    for word in extra:
        if not word:
            continue
        hits = len(re.findall(re.escape(word), text))
        if hits == 0:
            continue
        issues.append(
            ComposeIssue(
                check="user_pattern",
                severity="warning",
                message=f"你标记过的套话「{word}」出现 {hits} 次",
                evidence=word,
            )
        )
    return issues
