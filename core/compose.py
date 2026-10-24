"""创作机检 —— 创作模式的确定性结构检查。

与 25 维检测引擎的分工：这里只做「创作合同」层的结构核对
（步骤完整性、术语漂移、句长、体裁套话、圣经一致性），
不判断 AI 味浓度；浓度与套话仍走 Detector。
全部纯函数，零网络零模型，可独立单测。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

# 与 detector.py 同一约定：关键词含元字符时按正则解释，否则按字面量
_REGEX_METACHARS = set(".^$*+?{}[]\\|()")

# 句子切分：句末标点、分号与换行都算句界
_SENTENCE_SPLIT = re.compile(r"[。！？；!?;\n]+")
# 编号步骤：行首数字编号或「步骤 N」
_STEP_HEAD = re.compile(r"^\s*(?:\d{1,3}[.、)）]|步骤\s*\d+[:：.、]?\s*)", re.MULTILINE)
# 标题行：markdown 井号或「第 N 章/节」
_HEADING = re.compile(r"^\s*(?:#{1,6}\s|第[一二三四五六七八九十百\d]+[章节])")


@dataclass
class ComposeIssue:
    """创作机检的一个发现。severity：error=必须处理 / warning=建议处理 / info=提醒"""

    check: str
    severity: str
    message: str
    evidence: Optional[str] = None
    location: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "check": self.check,
            "severity": self.severity,
            "message": self.message,
            "evidence": self.evidence,
            "location": self.location,
        }


def _compile_keyword(kw: str) -> Optional[re.Pattern]:
    if not kw:
        return None
    try:
        pattern = kw if (_REGEX_METACHARS & set(kw)) else re.escape(kw)
        return re.compile(pattern)
    except re.error:
        return None


def split_sentences(text: str) -> list[str]:
    """切成句子（去掉空句），保留原顺序。"""
    return [s.strip() for s in _SENTENCE_SPLIT.split(text) if s and s.strip()]


def _visible_len(s: str) -> int:
    """可见长度：去掉空白与标点后的字符数。"""
    return len(re.sub(r"[\s，。！？；：、「」『』（）()《》\"'…—,.:;!?-]", "", s))


def check_sentence_length(text: str, max_len: int = 60) -> list[ComposeIssue]:
    """单句超长。中文可读性的硬指标：读者要一口气读完。"""
    issues: list[ComposeIssue] = []
    for sentence in split_sentences(text):
        length = _visible_len(sentence)
        if length > max_len:
            issues.append(
                ComposeIssue(
                    check="sentence_length",
                    severity="warning",
                    message=f"单句 {length} 字，超过 {max_len} 字上限，建议断句",
                    evidence=sentence[:80],
                )
            )
    return issues


def check_step_completeness(text: str, expected_keywords: list[str]) -> list[ComposeIssue]:
    """步骤完整性：编号步骤块内要有「预期结果」，有操作没预期读者就断在半路。"""
    if not text.strip():
        return []
    expected = [_compile_keyword(kw) for kw in expected_keywords]
    expected = [p for p in expected if p]

    lines = text.splitlines()
    # 找出所有步骤行号与标题行号，标题截断步骤块
    step_lines: list[tuple[int, str]] = []
    heading_lines: set[int] = set()
    for i, line in enumerate(lines):
        if _HEADING.match(line):
            heading_lines.add(i)
        if _STEP_HEAD.match(line):
            step_lines.append((i, line.strip()))

    issues: list[ComposeIssue] = []
    step_starts = [s for s, _ in step_lines]
    # 步骤块由下一个步骤行或标题行截断：标题下的内容不属于上一步
    boundaries = sorted(set(step_starts) | heading_lines)
    for start, head in step_lines:
        end = len(lines)
        for b in boundaries:
            if b > start:
                end = b
                break
        block = "\n".join(lines[start:end])
        # 最小内容护栏：去掉编号后正文过短视为目录项/占位，跳过
        head_content = _STEP_HEAD.sub("", head, count=1)
        body = "\n".join(lines[start + 1 : end])
        if _visible_len(head_content) + _visible_len(body) < 4:
            continue
        if any(p.search(block) for p in expected):
            continue
        issues.append(
            ComposeIssue(
                check="step_completeness",
                severity="warning",
                message="这一步只有操作，没有预期结果——读者做完不知道自己有没有做对",
                evidence=head[:60],
                location=f"行 {start + 1}",
            )
        )
    return issues


def check_term_drift(text: str, terms: list[dict]) -> list[ComposeIssue]:
    """术语漂移：同一概念出现第二叫法。术语表来自创作合同，一词一义。"""
    issues: list[ComposeIssue] = []
    for entry in terms:
        term = (entry or {}).get("term", "").strip()
        if not term:
            continue
        variants = [v for v in (entry.get("variants") or []) if v and v != term]
        if not variants:
            continue
        for variant in variants:
            pat = _compile_keyword(variant)
            if pat is None:
                continue
            hits = len(pat.findall(text))
            if hits == 0:
                continue
            issues.append(
                ComposeIssue(
                    check="term_drift",
                    severity="error",
                    message=f"术语漂移：应统一用「{term}」，正文出现 {hits} 处「{variant}」",
                    evidence=variant,
                )
            )
    return issues


def check_cliche(text: str, keywords: list[str]) -> list[ComposeIssue]:
    """体裁套话：该体裁里出现即提示的词（技术文档的营销话术等）。"""
    issues: list[ComposeIssue] = []
    for kw in keywords:
        pat = _compile_keyword(kw)
        if pat is None:
            continue
        hits = len(pat.findall(text))
        if hits == 0:
            continue
        sample = pat.search(text)
        issues.append(
            ComposeIssue(
                check="genre_cliche",
                severity="warning",
                message=f"体裁套话「{kw}」出现 {hits} 次，换成具体事实",
                evidence=sample.group(0) if sample else kw,
            )
        )
    return issues


def doc_check(text: str, config: dict) -> dict:
    """技术文档机检入口。config 来自 rules/compose/tech.yaml 与创作合同合并。"""
    sentence_cfg = config.get("sentence") or {}
    steps_cfg = config.get("steps") or {}
    issues: list[ComposeIssue] = []
    issues.extend(check_sentence_length(text, int(sentence_cfg.get("max_length", 60))))
    if steps_cfg.get("enabled", True):
        issues.extend(check_step_completeness(text, steps_cfg.get("expected_keywords") or []))
    issues.extend(check_term_drift(text, config.get("terms") or []))
    issues.extend(check_cliche(text, config.get("cliche_keywords") or []))
    sentences = split_sentences(text)
    return {
        "issues": [i.to_dict() for i in issues],
        "stats": {
            "chars": len(text),
            "sentences": len(sentences),
            "avg_sentence_length": round(
                sum(_visible_len(s) for s in sentences) / max(1, len(sentences)), 1
            ),
            "longest_sentence": max((_visible_len(s) for s in sentences), default=0),
        },
    }
