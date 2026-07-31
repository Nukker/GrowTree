from datetime import date

from pydantic import BaseModel


class OverviewStat(BaseModel):
    total_minutes: int
    record_count: int
    active_days: int          # 有学习记录的自然日数
    avg_minutes_per_day: float  # 总时长 / 有记录天数,保留 1 位


class StreakStat(BaseModel):
    current: int   # 截至今天的连续打卡天数(今天或昨天有记录才延续)
    longest: int   # 历史最长连续天数


class SubjectSlice(BaseModel):
    subject_id: int
    subject_name: str
    minutes: int
    percent: float  # 占总时长百分比,保留 1 位


class DailyPoint(BaseModel):
    date: date
    minutes: int


class MasteryStat(BaseModel):
    good: int
    normal: int
    review: int


class StatsOut(BaseModel):
    range_days: int | None       # 请求的区间;null 表示全部
    start_date: date | None      # 趋势/区间起始日;全部模式下为最早记录日
    end_date: date               # 通常为今天
    overview: OverviewStat
    streak: StreakStat
    subjects: list[SubjectSlice]
    daily_trend: list[DailyPoint]
    mastery: MasteryStat
