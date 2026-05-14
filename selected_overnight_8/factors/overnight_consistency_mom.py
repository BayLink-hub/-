"""Stable overnight momentum factor."""

from selected_factor_lib import cross_sectional_zscore

FACTOR_NAME = "overnight_consistency_mom"
DESCRIPTION = "隔夜稳定动量：z(20 日隔夜收益) + z(20 日隔夜胜率) - z(20 日隔夜波动)。"
FORMULA = "ZScore(TS_Sum(R_overnight,20)) + ZScore(WinRate_overnight_20) - ZScore(TS_Std(R_overnight,20))"
CONSTRUCTION = "R_overnight=Open/PreClose-1；计算 20 日隔夜累计收益、20 日隔夜胜率、20 日隔夜收益波动率，每日横截面标准化后做“收益+胜率-波动”。"
DATA_STATUS = "需要 Open、PreClose。"
WINDOW = 20


def build_factor(x):
    return (
        cross_sectional_zscore(x["overnight_20"])
        + cross_sectional_zscore(x["overnight_up_ratio_20"])
        - cross_sectional_zscore(x["overnight_std_20"])
    )
