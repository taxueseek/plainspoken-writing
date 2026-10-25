"""设置模块测试 —— settings.md 解析、加法门控、语言判定。"""

from pathlib import Path

from core import settings


# ── 解析 ──


def test_settings_parse(tmp_path):
    p = tmp_path / "settings.md"
    p.write_text(
        "# 我的设置\n- 加法: off\n- 语言: en\n", encoding="utf-8"
    )
    loaded = settings.load_settings(path=p)
    assert loaded["addition"] == "off"
    assert loaded["language"] == "en"
    assert loaded["loaded"] is True
    assert loaded["warnings"] == []


def test_settings_english_keys_and_trailing_comment(tmp_path):
    p = tmp_path / "settings.md"
    p.write_text(
        "- addition: gated   # 有参考才加法\n- language: zh\n", encoding="utf-8"
    )
    loaded = settings.load_settings(path=p)
    assert loaded["addition"] == "gated"
    assert loaded["language"] == "zh"


def test_settings_missing_file_falls_back_to_defaults(tmp_path):
    loaded = settings.load_settings(path=tmp_path / "nope.md")
    assert loaded["addition"] == settings.DEFAULTS["addition"] == "gated"
    assert loaded["language"] == settings.DEFAULTS["language"] == "auto"
    assert loaded["loaded"] is False
    assert loaded["warnings"] == []


def test_settings_bad_value_warns_and_falls_back(tmp_path):
    p = tmp_path / "settings.md"
    p.write_text("- 加法: always\n", encoding="utf-8")
    loaded = settings.load_settings(path=p)
    assert loaded["addition"] == "gated"
    assert loaded["loaded"] is False
    assert any("always" in w for w in loaded["warnings"])


def test_settings_unknown_key_warns(tmp_path):
    p = tmp_path / "settings.md"
    p.write_text("- 语气: 犀利\n", encoding="utf-8")
    loaded = settings.load_settings(path=p)
    assert any("语气" in w for w in loaded["warnings"])


def test_settings_path_env_override(tmp_path):
    custom = tmp_path / "custom.md"
    assert settings.settings_path({"PLAINSPOKEN_SETTINGS": str(custom)}) == custom
    assert settings.settings_path({}) == (
        Path.home() / ".config" / "plainspoken" / "settings.md"
    )


# ── 语言判定 ──


def test_detect_language_chinese():
    assert settings.detect_language("这是一段中文正文。") == "zh"


def test_detect_language_english():
    assert settings.detect_language("This is an ordinary English paragraph.") == "en"


def test_detect_language_chinese_with_english_terms_stays_chinese():
    # 中文正文夹英文术语，纯多数表决会误判成 en
    text = "我们用的是 React 和 TypeScript，但这段文字本身是中文写的。"
    assert settings.detect_language(text) == "zh"


def test_detect_language_english_with_traces_of_chinese_stays_english():
    text = "The API returns a JSON payload. 中文 only appears in this fragment."
    assert settings.detect_language(text) == "en"


def test_detect_language_no_letters_defaults_to_chinese():
    assert settings.detect_language("12345 !!! ---") == "zh"
    assert settings.detect_language("") == "zh"


def test_resolve_language_respects_explicit_setting():
    text = "This is English text."
    assert settings.resolve_language("zh", text) == "zh"
    assert settings.resolve_language("auto", text) == "en"


# ── 加法门控 ──


def test_addition_off_is_a_hard_gate():
    assert settings.addition_enabled("off", has_reference=True, has_style=True) is False


def test_addition_gated_requires_reference_or_style():
    assert settings.addition_enabled("gated") is False
    assert settings.addition_enabled("gated", has_reference=True) is True
    assert settings.addition_enabled("gated", has_style=True) is True


def test_addition_defaults_when_setting_missing():
    assert settings.addition_enabled("", has_style=True) is True
    assert settings.addition_enabled("", has_style=False) is False
