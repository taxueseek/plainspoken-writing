"""鱼八股与跨模型口癖回归测试：新增句式能命中，常见人写句不误报。"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.detector import Detector
from core.validator import Validator


def _dims(text: str) -> dict[int, object]:
    return {d.dimension_id: d for d in Detector().analyze(text).dimensions}


def test_contrast_without_er_is_counted():
    """「不是 X，是 Y」「这不是 X。这是 Y」省掉「而」也要计数。"""
    text = "这不是失败。这是重启。不是你不努力，是方向错了。"
    assert _dims(text)[8].frequency == 2
    assert _dims(text)[8].triggered


def test_shi_bu_shi_question_not_counted_as_contrast():
    text = "他是不是来了，是吗？不是所有表都要迁，日志表先留着。"
    assert _dims(text)[8].frequency == 0


def test_short_burst_cascade_hits_only_at_sentence_start():
    assert _dims("嗯。知道了。我在。")[4].frequency == 1
    # 长句尾巴不能被截成短句
    assert _dims("我今天下午去超市买了很多东西。好吧。")[4].frequency == 0


def test_therapy_speak_triggers_empty_emotion():
    text = "我接住你了，稳稳接住。你值得被看见，也允许自己慢一点。"
    assert _dims(text)[3].triggered


def test_cross_model_chat_residue_triggers_dim14():
    text = "好问题！先改配置。要不要我帮你写个脚本？如果你愿意的话，我可以再帮你做一版。"
    assert _dims(text)[14].triggered


def test_tech_mysticism_and_jargon():
    dims = _dims("你在量子纠缠里狠狠下坠。说穿了，这才是生活的真相，先祛魅再解构。")
    assert dims[15].triggered
    assert dims[23].triggered


def test_stage_directions_need_two():
    assert _dims("（笑）好吧，我认了。")[13].frequency == 0
    assert _dims("（笑）好吧。（扶额）我认了。")[13].frequency == 2


def test_plain_human_text_no_new_hits():
    text = ("上周我把数据库从 MySQL 迁到 Postgres，改了三个字段，跑了两遍迁移脚本才通过。"
            "日志表先留着，下个月再迁。")
    dims = _dims(text)
    for did in (3, 4, 7, 8, 13, 14, 15, 23, 25):
        assert dims[did].frequency == 0, f"#{did} 误报"


def test_validator_counts_contrast_without_er():
    v = Validator()
    assert v._check_binary_contrast("不是你不努力，是方向错了。") == 0.8
    assert v._check_binary_contrast("这不是失败。这是重启。不是你不努力，是方向错了。") == 0.4
