"""Low-crowding overnight win-rate factor."""

from selected_factor_lib import cross_sectional_zscore

FACTOR_NAME = "overnight_winrate_turnover"
DESCRIPTION = "低拥挤隔夜胜率：z(20 日隔夜胜率) - z(20 日换手)。"
FORMULA = "ZScore(TS_Count(R_overnight > 0, 20) / 20) - ZScore(TS_Mean(Turnover, 20))"
CONSTRUCTION = "R_overnight=Open/PreClose-1；Turnover=Amount/FloatCap；分别计算过去 20 日隔夜胜率和 20 日平均换手率，每日横截面 z-score 后相减。"
DATA_STATUS = "需要 Open、PreClose、Amount、FloatCap。"
WINDOW = 20


def build_factor(x):
    return cross_sectional_zscore(x["overnight_up_ratio_20"]) - cross_sectional_zscore(x["turnover_20"])
