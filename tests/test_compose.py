"""创作机检测试 —— compose / story_bible / user_patterns / compose-check CLI。

规则改动的教训（见 README v1.9.0）：回归语料对规则改动不敏感，
新增检查项必须自己带正反例单测。
"""

import json

import pytest

from core import compose, story_bible, user_patterns
from core.detector import Detector
from cli import cmd_analyze, cmd_compose_check


# ── 句长 ─────────────────────────────────────────────

def test_sentence_length_flags_overlong():
    text = "这" * 70 + "。短句。"
    issues = compose.check_sentence_length(text, max_len=60)
    assert len(issues) == 1
    assert issues[0].check == "sentence_length"


def test_sentence_length_passes_short():
    assert compose.check_sentence_length("一句话说明白。第二句也不长。", max_len=60) == []


# ── 步骤完整性 ────────────────────────────────────────

EXPECTED = ["预期", "会看到", "输出", "成功"]


def test_step_missing_expectation_flagged():
    text = "## 安装\n\n1. 运行 install.sh\n2. 重启终端\n"
    issues = compose.check_step_completeness(text, EXPECTED)
    assert len(issues) == 2
    assert issues[0].check == "step_completeness"


def test_step_with_expectation_passes():
    text = "## 安装\n\n1. 运行 install.sh\n终端会看到安装完成的提示。\n2. 重启终端\n新开一个窗口即可成功。\n"
    assert compose.check_step_completeness(text, EXPECTED) == []


def test_step_block_bounded_by_heading():
    # 步骤块应被下一个标题截断，标题下的内容不算上一步的预期
    text = "1. 运行 install.sh\n\n## 故障排查\n\n检查网络。会看到日志。\n"
    issues = compose.check_step_completeness(text, EXPECTED)
    assert len(issues) == 1


# ── 术语漂移 ──────────────────────────────────────────

def test_term_drift_flagged():
    text = "打开控制面板。控制台里选择设置。"
    issues = compose.check_term_drift(text, [{"term": "控制面板", "variants": ["控制台"]}])
    assert len(issues) == 1
    assert issues[0].severity == "error"
    assert "控制台" in issues[0].message


def test_term_drift_clean():
    assert compose.check_term_drift("只用控制面板。", [{"term": "控制面板", "variants": ["控制台"]}]) == []


# ── 体裁套话 ──────────────────────────────────────────

def test_cliche_flagged_with_count():
    issues = compose.check_cliche("这个功能非常强大，完美替代旧版。", ["强大", "完美"])
    assert len(issues) == 2
    assert "1 次" in issues[0].message


def test_cliche_regex_keyword():
    issues = compose.check_cliche("随着业务的发展需要。", ["随着.*的发展"])
    assert len(issues) == 1


# ── doc_check 汇总 ────────────────────────────────────

def test_doc_check_aggregates_and_stats():
    config = {
        "sentence": {"max_length": 60},
        "steps": {"enabled": True, "expected_keywords": EXPECTED},
        "cliche_keywords": ["赋能"],
        "terms": [],
    }
    text = "1. 执行命令。页面将显示成功。\n我们要赋能开发者。\n"
    result = compose.doc_check(text, config)
    assert result["stats"]["sentences"] >= 2
    assert any(i["check"] == "genre_cliche" for i in result["issues"])
    assert not any(i["check"] == "step_completeness" for i in result["issues"])


# ── 圣经 ─────────────────────────────────────────────

@pytest.fixture
def bible() -> story_bible.StoryBible:
    return story_bible.load_bible(
        {
            "characters": {
                "林晚": {"aliases": ["晚姐"], "status": "活跃"},
                "陈舟": {"aliases": [], "status": "活跃"},
            },
            "timeline": [{"chapter": 1, "event": "雨夜初遇"}],
            "foreshadowing": [
                {"id": "铜钥匙", "planted_chapter": 1, "expected_chapter": 3, "status": "open"}
            ],
            "rules": ["此世界没有魔法"],
        }
    )


def test_bible_load_rejects_bad_shape():
    with pytest.raises(ValueError):
        story_bible.load_bible({"characters": ["林晚"]})
    with pytest.raises(ValueError):
        story_bible.load_bible({"foreshadowing": [{"note": "缺 id"}]})


def test_outline_unknown_character(bible):
    result = story_bible.check_outline(bible, 2, ["林晚", "老王"])
    assert not result["passed"]
    assert result["issues"][0]["check"] == "unknown_character"


def test_outline_alias_resolves(bible):
    result = story_bible.check_outline(bible, 2, ["晚姐"])
    assert result["passed"]


def test_outline_foreshadow_due_reminder(bible):
    result = story_bible.check_outline(bible, 3, ["林晚"])
    assert result["passed"]
    assert any("铜钥匙" in r for r in result["reminders"])


def test_outline_rules_passed_through(bible):
    result = story_bible.check_outline(bible, 2, ["陈舟"])
    assert any("没有魔法" in r for r in result["reminders"])


def test_chapter_undeclared_presence(bible):
    result = story_bible.check_chapter(bible, 2, "林晚推门进来。", declared_present=["陈舟"])
    checks = {i["check"] for i in result["issues"]}
    assert "undeclared_presence" in checks
    assert "declared_absence" in checks
    assert result["present"] == ["林晚"]


def test_chapter_new_character_needs_registration(bible):
    result = story_bible.check_chapter(bible, 2, "老王笑了一声。", characters_introduced=["老王"])
    assert not result["passed"]
    assert result["suggested_entries"] and "老王" in result["suggested_entries"][0]


def test_chapter_duplicate_registration(bible):
    result = story_bible.check_chapter(bible, 2, "", characters_introduced=["林晚"])
    assert any(i["check"] == "duplicate_registration" for i in result["issues"])


# ── 用户词表 ──────────────────────────────────────────

def test_user_patterns_parse(tmp_path):
    p = tmp_path / "user-patterns.md"
    p.write_text("# 注释\n- 放行: 可能, 也许\n- 新增：赋能、抓手\n", encoding="utf-8")
    loaded = user_patterns.load_user_patterns(path=p)
    assert loaded["loaded"]
    assert loaded["allow"] == ["可能", "也许"]
    assert loaded["extra"] == ["赋能", "抓手"]


def test_user_patterns_missing_file_is_empty(tmp_path):
    loaded = user_patterns.load_user_patterns(path=tmp_path / "nope.md")
    assert not loaded["loaded"] and loaded["allow"] == []


def test_allow_lowers_concentration_and_exempts_dimension():
    text = "综上所述，这一举措是至关重要的，我们要持续推进。" * 3
    base = Detector().analyze(text)
    assert base.concentration_score > 0
    # 放行「至关重要」：证据含该词的维度被豁免，浓度只能降不能升
    exempted = Detector().analyze(text, allow=["至关重要"])
    assert exempted.concentration_score < base.concentration_score
    assert all("至关重要" not in (d.evidence_text or "") for d in exempted.triggered_dimensions())


def test_analyze_reports_patterns_applied():
    payload = {"text": "综上所述，这一举措是至关重要的。", "patterns": {"allow": ["至关重要"], "extra": []}}
    result = cmd_analyze(payload)
    assert result["patterns_applied"]["allow"] == ["至关重要"]


# ── compose-check CLI ────────────────────────────────

TECH_TEXT = (
    "## 安装\n\n1. 运行 `install.sh`。\n终端将显示安装完成的输出。\n"
    "2. 重启终端。\n\n我们要赋能开发者的日常工作流。"
)


def test_cli_compose_check_tech():
    result = cmd_compose_check({"text": TECH_TEXT, "mode": "tech"})
    checks = {i["check"] for i in result["issues"]}
    assert "step_completeness" in checks      # 第 2 步无预期
    assert "genre_cliche" in checks           # 赋能
    assert "analysis" in result and result["mode"] == "tech"


def test_cli_compose_check_tech_terms():
    result = cmd_compose_check(
        {"text": "控制台里选择设置。", "mode": "tech", "terms": [{"term": "控制面板", "variants": ["控制台"]}]}
    )
    assert any(i["check"] == "term_drift" for i in result["issues"])


def test_cli_compose_check_fiction_outline_gate():
    bible = {"characters": {"林晚": {"aliases": []}}, "rules": ["此世界没有魔法"]}
    result = cmd_compose_check(
        {
            "text": "",
            "mode": "fiction",
            "chapter": 2,
            "bible": bible,
            "outline": {"characters": ["林晚", "老王"], "events": ["重逢"]},
        }
    )
    assert not result["outline_gate"]["passed"]
    assert result["outline_gate"]["issues"][0]["check"] == "unknown_character"


def test_cli_compose_check_fiction_chapter_gate(tmp_path):
    bible_path = tmp_path / "bible.yaml"
    bible_path.write_text(
        "characters:\n  林晚:\n    aliases: []\n", encoding="utf-8"
    )
    result = cmd_compose_check(
        {
            "text": "林晚收伞进门。",
            "mode": "fiction",
            "chapter": 2,
            "bible": {"path": str(bible_path)},
            "declared_present": [],
        }
    )
    assert any(i["check"] == "undeclared_presence" for i in result["chapter_gate"]["issues"])


def test_cli_compose_check_bad_mode():
    with pytest.raises(ValueError):
        cmd_compose_check({"text": "x", "mode": "poetry"})


def test_cli_compose_check_json_roundtrip():
    """CLI 子进程级冒烟：JSON 进 JSON 出，错误也不吐 traceback。"""
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    proc = subprocess.run(
        [sys.executable, str(root / "cli.py"), "compose-check"],
        input=json.dumps({"text": TECH_TEXT, "mode": "tech"}),
        capture_output=True, text=True, timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    parsed = json.loads(proc.stdout)
    assert parsed["mode"] == "tech"
