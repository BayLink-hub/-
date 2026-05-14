"""Low-turnover gap fade factor."""

from selected_factor_lib import cross_sectional_zscore

FACTOR_NAME = "gap_fade_low_turnover"
ALIASES = ["gap_fate_low_turnover"]
DESCRIPTION = "低换手跳空回落：z(隔夜收益 - 日内收益) - z(20 日换手)。"
FORMULA = "ZScore(R_overnight - R_intraday) - ZScore(TS_Mean(Turnover,20))"
CONSTRUCTION = "R_overnight=Open/PreClose-1；R_intraday=AdjClose/AdjOpen-1；Turnover=Amount/FloatCap；先计算跳空回落强度，再扣除 20 日平均换手率的截面拥挤度。"
DATA_STATUS = "需要 Open、PreClose、AdjOpen、AdjClose、Amount、FloatCap。"
WINDOW = 20


def build_factor(x):
    return cross_sectional_zscore(x["overnight"] - x["intraday"]) - cross_sectional_zscore(x["turnover_20"])
