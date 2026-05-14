"""Intraday reversal factor."""

FACTOR_NAME = "intraday_reversal"
DESCRIPTION = "日内收益反转。"
FORMULA = "-TS_Mean(R_intraday, 20)"
CONSTRUCTION = "R_intraday=AdjClose/AdjOpen-1；取过去 20 日日内收益均值的相反数，日内跌得越多因子值越高。"
DATA_STATUS = "需要 AdjOpen、AdjClose。"
WINDOW = 20


def build_factor(x):
    return -x["intraday"].rolling(WINDOW, min_periods=WINDOW).mean()
