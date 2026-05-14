# Selected Overnight 8 Factors

这个包是从原始研究工程里单独拆出来的 8 个因子计算程序，方便在另一套数据和回测框架里复现。

## 文件结构

- `factors/`：8 个因子源码，每个文件只定义一个因子和 `build_factor(base_frames)`。
- `selected_factor_lib.py`：公共算子和基础矩阵构造函数。
- `run_selected_factors.py`：把字段矩阵读进来并输出 8 个 parquet 因子值的示例 runner。

## 输入数据格式

需要宽表矩阵，行是交易日，列是股票代码。每个字段一个文件，支持 parquet 或 csv。

必需字段：

- `Open`：未复权开盘价，用于隔夜收益。
- `PreClose`：昨收价，用于隔夜收益。
- `AdjOpen`：复权开盘价，用于日内收益。
- `AdjClose`：复权收盘价，用于日内收益。
- `Amount`：成交额。
- `FloatCap`：流通市值。

可选字段：

- `Universe`：股票池布尔矩阵。
- `Buyable`：可买入布尔矩阵。

文件命名示例：

```text
data/
  Open.parquet
  PreClose.parquet
  AdjOpen.parquet
  AdjClose.parquet
  Amount.parquet
  FloatCap.parquet
```

运行示例：

```bash
python run_selected_factors.py --data-dir data --output-dir outputs/selected_overnight_8
```

输出：

- `outputs/selected_overnight_8/*.parquet`：每个因子的原始因子值。
- `outputs/selected_overnight_8/manifest.csv`：因子说明、公式、覆盖日期。

## 因子构造

所有因子默认都是“因子值越高越偏多”的方向。

1. `overnight_winrate_turnover`

   低拥挤隔夜胜率。

   公式：`ZScore(TS_Count(R_overnight > 0, 20) / 20) - ZScore(TS_Mean(Turnover, 20))`

   构造：`R_overnight=Open/PreClose-1`，`Turnover=Amount/FloatCap`；分别计算 20 日隔夜胜率和 20 日平均换手率，每日横截面 z-score 后相减。

2. `overnight_consistency_mom`

   隔夜稳定动量。

   公式：`ZScore(TS_Sum(R_overnight,20)) + ZScore(WinRate_overnight_20) - ZScore(TS_Std(R_overnight,20))`

   构造：计算 20 日隔夜累计收益、20 日隔夜胜率、20 日隔夜收益波动率，每日横截面标准化后做“收益 + 胜率 - 波动”。

3. `gap_fade_strength`

   单日跳空后回落强度。

   公式：`ZScore(R_overnight - R_intraday)`

   构造：`R_intraday=AdjClose/AdjOpen-1`；用隔夜收益减日内收益刻画高开后回落或低开后修复的强度，并做每日横截面 z-score。

4. `gap_fade_low_turnover`

   低换手跳空回落。你消息里的 `gap_fate_low_turnover` 应该是这个因子名的笔误，源码里额外写了 alias。

   公式：`ZScore(R_overnight - R_intraday) - ZScore(TS_Mean(Turnover,20))`

   构造：先计算跳空回落强度，再扣除 20 日平均换手率的截面拥挤度。

5. `max_drawdown`

   隔夜最大回撤。

   公式：`Min(Cum_Return) / Max(Cum_Return)`

   构造：Return 取 `R_overnight`；在 20 日窗口内累乘得到 `Cum_Return=(1+R_overnight)` 的累计净值，返回窗口内最小累计净值 / 最大累计净值。数值越高表示窗口内隔夜净值回撤越小。

6. `win_rate`

   隔夜胜率。

   公式：`TS_Count(R_overnight > 0, 20) / 20`

   构造：统计过去 20 日隔夜收益大于 0 的交易日占比。

7. `intraday_reversal`

   日内收益反转。

   公式：`-TS_Mean(R_intraday, 20)`

   构造：取过去 20 日日内收益均值的相反数，日内跌得越多因子值越高。

8. `gs_mif_corr_desize_alpha`

   国盛研报 MIF 相关性因子，市值中性化后的 alpha 方向。

   公式：`-Residual(TS_Corr(abs(R_overnight), Turnover.shift(1), 20) ~ log(FloatCap))`

   构造：逐股票计算过去 20 日 `abs(R_overnight)` 与昨日换手率 `Turnover.shift(1)` 的滚动相关系数，再对 `log(FloatCap)` 横截面中性化。研报中 MIF 越大代表市场非有效性越强、未来收益越低；这里乘以 `-1`，使因子值越高越偏多。
