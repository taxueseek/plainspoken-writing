"""创作圣经 —— 小说创作模式的设定账本与三道门检查。

圣经（story bible）是长篇的确定性记忆：
人物卡、时间线、伏笔登记、世界观硬规则，YAML 落盘在工作区。
三道门：章前门（细纲核对）、章后门（在场核对与新增登记）。
全部纯函数，不写文件——登记建议以 YAML 片段返回，由人确认落盘。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .compose import ComposeIssue

FORESHADOW_OPEN = "open"
FORESHADOW_RESOLVED = "resolved"


@dataclass
class StoryBible:
    """设定账本。characters：canonical 名 -> {aliases, status, note}"""

    characters: dict[str, dict] = field(default_factory=dict)
    timeline: list[dict] = field(default_factory=list)
    foreshadowing: list[dict] = field(default_factory=list)
    rules: list[str] = field(default_factory=list)

    def name_index(self) -> dict[str, str]:
        """别名 -> 正名 的索引（正名也含在内）。"""
        index: dict[str, str] = {}
        for name, info in self.characters.items():
            index[name] = name
            for alias in (info or {}).get("aliases") or []:
                if alias:
                    index[alias] = name
        return index


def load_bible(data: Optional[dict]) -> StoryBible:
    """从 dict 构建（YAML 已由调用方解析）；形状不对就报 ValueError。"""
    if data is None:
        return StoryBible()
    if not isinstance(data, dict):
        raise ValueError("圣经必须是 YAML 映射（characters / timeline / foreshadowing / rules）")
    characters_raw = data.get("characters") or {}
    if not isinstance(characters_raw, dict):
        raise ValueError("characters 必须是映射：人物名 -> {aliases, status, note}")
    characters: dict[str, dict] = {}
    for name, info in characters_raw.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"人物名不合法：{name!r}")
        info = info or {}
        characters[name.strip()] = {
            "aliases": [a for a in (info.get("aliases") or []) if a],
            "status": info.get("status") or "",
            "note": info.get("note") or "",
        }

    timeline = data.get("timeline") or []
    if not isinstance(timeline, list):
        raise ValueError("timeline 必须是列表：[{chapter, event}]")

    foreshadowing = data.get("foreshadowing") or []
    if not isinstance(foreshadowing, list):
        raise ValueError("foreshadowing 必须是列表：[{id, planted_chapter, expected_chapter, status}]")
    for item in foreshadowing:
        if not isinstance(item, dict) or not item.get("id"):
            raise ValueError(f"伏笔条目缺 id：{item!r}")

    rules = [r for r in (data.get("rules") or []) if r]
    return StoryBible(characters=characters, timeline=timeline, foreshadowing=foreshadowing, rules=rules)


def check_outline(
    bible: StoryBible,
    chapter: int,
    characters: list[str],
    events: Optional[list[str]] = None,
) -> dict:
    """章前门：细纲核对。细纲不过，不进正文。"""
    issues: list[ComposeIssue] = []
    reminders: list[str] = []
    index = bible.name_index()

    for name in characters or []:
        if not name.strip():
            continue
        if name.strip() not in index:
            issues.append(
                ComposeIssue(
                    check="unknown_character",
                    severity="error",
                    message=f"出场人物「{name}」不在圣经里：在圣经登记，或改用已知人物",
                )
            )

    for item in bible.foreshadowing:
        if (item.get("status") or FORESHADOW_OPEN) != FORESHADOW_OPEN:
            continue
        expected = item.get("expected_chapter")
        if isinstance(expected, int) and expected <= chapter:
            reminders.append(
                f"伏笔「{item['id']}」（第 {item.get('planted_chapter')} 章埋设）已到回收窗口（预期第 {expected} 章）"
            )

    for rule in bible.rules:
        reminders.append(f"世界观硬规则：{rule}")

    return {
        "issues": [i.to_dict() for i in issues],
        "reminders": reminders,
        "passed": not issues,
    }


def check_chapter(
    bible: StoryBible,
    chapter: int,
    text: str,
    declared_present: Optional[list[str]] = None,
    characters_introduced: Optional[list[str]] = None,
) -> dict:
    """章后门：在场核对与新增登记。写手申报，引擎对照圣经。"""
    issues: list[ComposeIssue] = []
    index = bible.name_index()

    present: dict[str, list[str]] = {}
    if text:
        for alias, canonical in index.items():
            if alias and alias in text:
                present.setdefault(canonical, []).append(alias)

    if declared_present is not None:
        declared = {d.strip() for d in declared_present if d.strip()}
        for canonical in present:
            if canonical not in declared:
                issues.append(
                    ComposeIssue(
                        check="undeclared_presence",
                        severity="warning",
                        message=f"「{canonical}」在正文出场但细纲未申报：补申报，或确认是否误写",
                    )
                )
        for name in declared:
            if name not in present:
                issues.append(
                    ComposeIssue(
                        check="declared_absence",
                        severity="warning",
                        message=f"「{name}」申报出场但正文未见（名字或别名都没出现）",
                    )
                )

    new_entries: list[str] = []
    for name in characters_introduced or []:
        name = name.strip()
        if not name:
            continue
        if name in bible.characters:
            issues.append(
                ComposeIssue(
                    check="duplicate_registration",
                    severity="warning",
                    message=f"「{name}」已在圣经，不需要重复登记",
                )
            )
            continue
        issues.append(
            ComposeIssue(
                check="unregistered_new_character",
                severity="error",
                message=f"新人物「{name}」未登记进圣经——长篇的设定崩坏都从这里开始",
            )
        )
        new_entries.append(suggested_character_entry(name))

    return {
        "issues": [i.to_dict() for i in issues],
        "present": sorted(present),
        "suggested_entries": new_entries,
        "passed": not issues,
    }


def suggested_character_entry(name: str) -> str:
    """新人物登记建议（YAML 片段），人确认后粘进圣经。"""
    return (
        f"  {name}:\n"
        f"    aliases: []          # 正文里的称呼变体\n"
        f"    status: 活跃          # 活跃 / 退场 / 死亡\n"
        f"    note: \"\"             # 一句话定位，越短越好"
    )
