"""Guosheng MIF correlation factor, size-neutralized alpha direction."""

from selected_factor_lib import cross_sectional_residualize, rolling_corr

FACTOR_NAME = "gs_mif_corr_desize_alpha"
DESCRIPTION = "隔夜涨跌绝对值与昨日换手率相关性 MIF，市值中性化后的 alpha 方向。"
FORMULA = "-Residual(TS_Corr(abs(R_overnight), Turnover.shift(1), 20) ~ log(FloatCap))"
CONSTRUCTION = "R_overnight=Open/PreClose-1；Turnover=Amount/FloatCap；逐股票计算过去 20 日 abs(R_overnight) 与昨日换手率 Turnover.shift(1) 的滚动相关系数，再对 log(FloatCap) 横截面中性化。研报中 MIF 越大代表市场非有效性越强、未来收益越低；这里乘以 -1，使因子值越高越偏多。"
DATA_STATUS = "需要 Open、PreClose、Amount、FloatCap。"
WINDOW = 20


def build_factor(x):
    mif_raw = rolling_corr(x["overnight"].abs(), x["turnover_lag1"], WINDOW)
    mif_desize = cross_sectional_residualize(mif_raw, {"log_float_cap": x["log_float_cap"]})
    return -mif_desize
