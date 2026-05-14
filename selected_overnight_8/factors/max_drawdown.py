"""Overnight maximum drawdown factor."""

import numpy as np

FACTOR_NAME = "max_drawdown"
DESCRIPTION = "隔夜最大回撤。"
FORMULA = "Min(Cum_Return) / Max(Cum_Return)"
CONSTRUCTION = "Return 取 R_overnight；在 20 日窗口内累乘得到 Cum_Return=(1+R_overnight) 的累计净值，返回窗口内最小累计净值 / 最大累计净值。数值越高表示窗口内隔夜净值回撤越小。"
DATA_STATUS = "需要 Open、PreClose。"
WINDOW = 20


def _drawdown_ratio(values):
    curve = np.cumprod(1.0 + values)
    max_curve = np.nanmax(curve)
    if not np.isfinite(max_curve) or max_curve == 0:
        return np.nan
    return np.nanmin(curve) / max_curve


def build_factor(x):
    return x["overnight"].rolling(WINDOW, min_periods=WINDOW).apply(_drawdown_ratio, raw=True)
