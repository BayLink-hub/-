"""Overnight win-rate factor."""

FACTOR_NAME = "win_rate"
DESCRIPTION = "隔夜胜率。"
FORMULA = "TS_Count(R_overnight > 0, 20) / 20"
CONSTRUCTION = "R_overnight=Open/PreClose-1；统计过去 20 日隔夜收益大于 0 的交易日占比。"
DATA_STATUS = "需要 Open、PreClose。"
WINDOW = 20


def build_factor(x):
    return x["overnight"].gt(0).astype(float).rolling(WINDOW, min_periods=WINDOW).mean()
