# Platform preset subjects and categories (docs/PRD.md §4).
# Ordered lists; index drives the `sort` column.

SUBJECTS = ["语文", "数学", "英语", "科学"]

# subject name -> list of preset category names
PRESET_CATEGORIES = {
    "语文": ["小羊上山", "四五快读", "生字", "古诗", "绘本阅读"],
    "数学": ["莫比爱数学", "数字积木", "思维游戏"],
    "英语": ["RazABC", "Lingumi", "i2外教课", "自然拼读", "绘本听读"],
    "科学": ["科学启蒙绘本", "自然观察"],
}

# Preset public unit trees for categories that have a well-known, fixed grading
# structure. Compiled from public product info (see docs/SPEC.md notes):
#   - RazABC:  Reading A-Z 29-level sequence (aa, A..Z, Z1, Z2)
#   - 小羊上山: 儿童汉语分级读物 第1-4级
#   - 莫比爱数学: 官方三阶段 萌芽/探索/飞跃, 每阶段上/下册
#   - 四五快读: 经典 7 册
#   - Lingumi: 官方三级 Level 1-3
#
# Categories NOT listed here (生字/古诗/绘本阅读/数字积木/思维游戏/i2外教课/
# 自然拼读/绘本听读/科学启蒙绘本/自然观察) are open-ended and intentionally have
# no preset directory — they work in flow-log mode (record without a unit).
#
# Each entry is either a leaf name (str) or a dict {"name", "children": [...]}
# for a nested level. Order drives the `sort` column.
PRESET_UNITS = {
    "RazABC": [
        "aa 级",
        *[f"{c} 级" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"],
        "Z1 级",
        "Z2 级",
    ],
    "小羊上山": ["第1级", "第2级", "第3级", "第4级"],
    "莫比爱数学": [
        {"name": "萌芽篇（3-4岁）", "children": ["上册", "下册"]},
        {"name": "探索篇（4-5岁）", "children": ["上册", "下册"]},
        {"name": "飞跃篇（5-6岁）", "children": ["上册", "下册"]},
    ],
    "四五快读": [f"第{n}册" for n in ["一", "二", "三", "四", "五", "六", "七"]],
    "Lingumi": ["Level 1", "Level 2", "Level 3"],
}
