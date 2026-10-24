#!/usr/bin/env python3
"""Plainspoken Writing 的 JSON CLI。

给 DSH 插件、编辑器插件或其它宿主调用。只用标准库 + 项目自带规则，
输入 JSON 走 stdin（也支持 --text），输出 JSON 走 stdout。

用法：
    echo '{"text":"综上所述……"}' | python3 cli.py analyze
    echo '{"text":"……","mode":"auto"}' | python3 cli.py rewrite
    echo '{"original":"……","rewritten":"……"}' | python3 cli.py validate
    echo '{"text":"…","mode":"tech","terms":[…]}' | python3 cli.py compose-check
    echo '{"text":"…","mode":"fiction","bible":{…},"chapter":3,"outline":{…}}' | python3 cli.py compose-check

analyze / rewrite / validate 支持可选 "patterns": {"allow": [...], "extra": [...]}；
不传时自动读用户词表（~/.config/plainspoken/user-patterns.md，可经
PLAINSPOKEN_PATTERNS 覆盖路径），文件缺失按无词表处理。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.detector import Detector  # noqa: E402
from core.models import RewriteMode  # noqa: E402
from core.rules_loader import load_compose_config  # noqa: E402

# 惰性导入：rewriter / validator / compose / story_bible / user_patterns / yaml
# 只在对应命令真正跑到时才加载。单次调用的总耗时里解释器启动+导入占七成，
# analyze / validate 这类热路径不付它们的钱（实测每次省约 6ms）。


def _dimension_payload(d) -> dict:
    return {
        "id": d.dimension_id,
        "name": d.dimension_name,
        "label_cn": d.label_cn,
        "triggered": d.triggered,
        "severity": round(d.severity, 3),
        "frequency": d.frequency,
        "evidence": d.evidence_text,
        "suggestion": d.suggestion,
        "evidence_tag": d.evidence_tag.value,
    }


def _analysis_payload(analysis) -> dict:
    triggered = analysis.triggered_dimensions()
    return {
        "concentration": analysis.concentration.value,
        "concentration_label": analysis.concentration.label_cn(),
        "concentration_score": analysis.concentration_score,
        "genre": analysis.genre.value,
        "triggered_count": len(triggered),
        "dimensions": [
            _dimension_payload(d)
            for d in sorted(triggered, key=lambda x: x.severity, reverse=True)
        ],
        "anchors": [
            {
                "text": a.text,
                "type": a.anchor_type.value,
                "confidence": a.confidence,
                "protected": a.is_protected,
            }
            for a in analysis.anchor_points
        ],
        "content_quality": (
            {
                "information_density": analysis.content_quality.information_density,
                "specificity": analysis.content_quality.specificity,
                "stance_clarity": analysis.content_quality.stance_clarity,
                "logic_chain": analysis.content_quality.logic_chain,
                "material_match": analysis.content_quality.material_match,
                "purity": analysis.content_quality.purity,
                "passed_count": analysis.content_quality.passed_count,
                "should_proceed": analysis.content_quality.should_proceed,
            }
            if analysis.content_quality
            else None
        ),
        "suggestions": analysis.suggestions,
    }


def _rewrite_payload(result) -> dict:
    return {
        "original": result.original,
        "rewritten": result.rewritten,
        "changed": result.rewritten is not None and result.rewritten != result.original,
        "changes": result.changes,
        "quality_grade": result.quality_grade.value if result.quality_grade else None,
        "passed": result.passed,
        "iteration": result.iteration,
        "hard_criteria": result.hard_criteria,
        "soft_criteria": result.soft_criteria,
    }


def _resolve_patterns(payload: dict) -> dict:
    """patterns 来源：payload 显式给出优先；否则自动读用户词表。"""
    patterns = payload.get("patterns")
    if isinstance(patterns, dict):
        return {
            "path": "",
            "allow": [w for w in patterns.get("allow") or [] if isinstance(w, str)],
            "extra": [w for w in patterns.get("extra") or [] if isinstance(w, str)],
            "loaded": True,
        }
    from core import user_patterns  # 惰性：只在未显式传词表时才读盘

    return user_patterns.load_user_patterns()


def cmd_analyze(payload: dict) -> dict:
    from core import user_patterns  # 惰性

    text = payload.get("text", "")
    patterns = _resolve_patterns(payload)
    result = _analysis_payload(Detector().analyze(text, allow=patterns["allow"]))
    top = payload.get("top")
    if isinstance(top, int) and 1 <= top <= 25:
        result["dimensions"] = result["dimensions"][:top]
    extra_hits = user_patterns.scan_extra(text, patterns["extra"])
    if extra_hits:
        result["user_pattern_hits"] = [i.to_dict() for i in extra_hits]
    result["patterns_applied"] = {
        "path": patterns["path"],
        "allow": patterns["allow"],
        "extra": patterns["extra"],
    }
    return result


def cmd_rewrite(payload: dict) -> dict:
    from core.rewriter import Rewriter  # 惰性

    text = payload.get("text", "")
    mode_name = payload.get("mode", "auto")
    mode = {
        "auto": RewriteMode.AUTO,
        "question": RewriteMode.QUESTION_DRIVEN,
        "hybrid": RewriteMode.HYBRID,
    }.get(mode_name, RewriteMode.AUTO)
    analysis = Detector().analyze(text, allow=_resolve_patterns(payload)["allow"])
    result = Rewriter().rewrite(text, analysis, mode)
    return {
        "analysis": _analysis_payload(analysis),
        "rewrite": _rewrite_payload(result),
    }


def cmd_validate(payload: dict) -> dict:
    from core.validator import Validator  # 惰性

    original = payload.get("original", "")
    rewritten = payload.get("rewritten")
    analysis = Detector().analyze(original)
    result = Validator().validate(original, rewritten, analysis)
    return _rewrite_payload(result)


COMPOSE_MODES = ("tech", "fiction")


def _load_bible(payload_bible) -> "story_bible.StoryBible":
    """bible 来源：dict 直接用；{"path": ...} 读 YAML 文件；缺失给空圣经。"""
    import yaml  # 惰性
    from core import story_bible  # 惰性

    if not payload_bible:
        return story_bible.StoryBible()
    if isinstance(payload_bible, dict) and isinstance(payload_bible.get("path"), str):
        with open(payload_bible["path"], encoding="utf-8") as f:
            return story_bible.load_bible(yaml.safe_load(f))
    return story_bible.load_bible(payload_bible)


def cmd_compose_check(payload: dict) -> dict:
    """创作机检：体裁结构检查 + 25 维检测。tech=技术文档，fiction=小说。"""
    from core import compose as compose_checks  # 惰性
    from core import story_bible  # 惰性
    from core import user_patterns  # 惰性

    text = payload.get("text", "")
    mode = (payload.get("mode") or "").strip().lower()
    if mode not in COMPOSE_MODES:
        raise ValueError(f"mode 必须是 {' / '.join(COMPOSE_MODES)}")
    patterns = _resolve_patterns(payload)
    allow = patterns["allow"]

    result: dict = {"mode": mode}
    config = load_compose_config(mode)

    if mode == "tech":
        terms = payload.get("terms")
        if isinstance(terms, list) and terms:
            config = {**config, "terms": [t for t in terms if isinstance(t, dict)]}
        result.update(compose_checks.doc_check(text, config))

    if mode == "fiction":
        bible = _load_bible(payload.get("bible"))
        chapter = payload.get("chapter")
        chapter_no = chapter if isinstance(chapter, int) else 0
        outline = payload.get("outline")
        if isinstance(outline, dict):
            gate = story_bible.check_outline(
                bible,
                chapter_no,
                [c for c in outline.get("characters") or [] if isinstance(c, str)],
                outline.get("events") if isinstance(outline.get("events"), list) else None,
            )
            result["outline_gate"] = gate
        if text:
            declared = payload.get("declared_present")
            introduced = payload.get("characters_introduced")
            post = story_bible.check_chapter(
                bible,
                chapter_no,
                text,
                declared_present=[d for d in declared if isinstance(d, str)] if isinstance(declared, list) else None,
                characters_introduced=[c for c in introduced if isinstance(c, str)] if isinstance(introduced, list) else None,
            )
            result["chapter_gate"] = post
            min_chars = (config.get("chapter") or {}).get("min_chars", 0)
            if isinstance(min_chars, int) and min_chars and 0 < len(text.strip()) < min_chars:
                result.setdefault("issues", []).append(
                    compose_checks.ComposeIssue(
                        check="chapter_length",
                        severity="info",
                        message=f"本章 {len(text.strip())} 字，低于 {min_chars} 字——短章要是有意的，忽略这条",
                    ).to_dict()
                )

    analysis = Detector().analyze(text, allow=allow)
    result["analysis"] = _analysis_payload(analysis)
    top = payload.get("top")
    if isinstance(top, int) and 1 <= top <= 25:
        result["analysis"]["dimensions"] = result["analysis"]["dimensions"][:top]
    extra_hits = user_patterns.scan_extra(text, patterns["extra"])
    if extra_hits:
        result["user_pattern_hits"] = [i.to_dict() for i in extra_hits]
    result["patterns_applied"] = {
        "path": patterns["path"],
        "allow": patterns["allow"],
        "extra": patterns["extra"],
    }
    return result


COMMANDS = {
    "analyze": cmd_analyze,
    "rewrite": cmd_rewrite,
    "validate": cmd_validate,
    "compose-check": cmd_compose_check,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Plainspoken Writing JSON CLI")
    parser.add_argument("command", choices=sorted(COMMANDS))
    parser.add_argument("--text", default=None, help="直接传文本，省略则从 stdin 读 JSON")
    parser.add_argument("--mode", default="auto", choices=["auto", "question", "hybrid"])
    args = parser.parse_args()

    try:
        if args.text is not None:
            payload = {"text": args.text}
            if args.command != "compose-check":
                payload["mode"] = args.mode
        else:
            raw = sys.stdin.read().strip()
            payload = json.loads(raw) if raw else {}
        result = COMMANDS[args.command](payload)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:  # 宿主需要可解析的错误，而不是 traceback
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
