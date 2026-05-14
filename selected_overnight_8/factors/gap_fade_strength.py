"""Gap fade strength factor."""

from selected_factor_lib import cross_sectional_zscore

FACTOR_NAME = "gap_fade_strength"
DESCRIPTION = "单日跳空后回落强度：z(隔夜收益 - 日内收益)。"
FORMULA = "ZScore(R_overnight - R_intraday)"
CONSTRUCTION = "R_overnight=Open/PreClose-1；R_intraday=AdjClose/AdjOpen-1；用隔夜收益减日内收益刻画高开后回落或低开后修复的强度，并做每日横截面 z-score。"
DATA_STATUS = "需要 Open、PreClose、AdjOpen、AdjClose。"
WINDOW = 1


def build_factor(x):
    return cross_sectional_zscore(x["overnight"] - x["intraday"])
