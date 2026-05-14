"""Selected overnight factor utilities.

This file is intentionally small and self-contained so the factor files can be
copied into another research environment without depending on the original
backtest project.
"""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Callable, Dict, Iterable, List, Optional

import numpy as np
import pandas as pd


FactorBuilder = Callable[[Dict[str, pd.DataFrame]], pd.DataFrame]


@dataclass(frozen=True)
class FactorModule:
    name: str
    description: str
    path: Path
    builder: FactorBuilder
    formula: str = ""
    construction: str = ""
    data_status: str = ""
    window: int = 20


def safe_div(numerator: pd.DataFrame, denominator: pd.DataFrame) -> pd.DataFrame:
    return numerator.div(denominator.replace(0, np.nan)).replace([np.inf, -np.inf], np.nan)


def rolling_sum(frame: pd.DataFrame, window: int) -> pd.DataFrame:
    return frame.rolling(window, min_periods=window).sum()


def rolling_mean(frame: pd.DataFrame, window: int) -> pd.DataFrame:
    return frame.rolling(window, min_periods=window).mean()


def rolling_std(frame: pd.DataFrame, window: int) -> pd.DataFrame:
    return frame.rolling(window, min_periods=window).std(ddof=0)


def rolling_corr(left: pd.DataFrame, right: pd.DataFrame, window: int) -> pd.DataFrame:
    return left.rolling(window, min_periods=window).corr(right)


def cross_sectional_zscore(frame: pd.DataFrame) -> pd.DataFrame:
    mean = frame.mean(axis=1)
    std = frame.std(axis=1, ddof=0).replace(0, np.nan)
    return frame.sub(mean, axis=0).div(std, axis=0)


def cross_sectional_residualize(
    target: pd.DataFrame,
    exposures: Dict[str, pd.DataFrame],
    min_valid: int = 100,
) -> pd.DataFrame:
    residual = pd.DataFrame(np.nan, index=target.index, columns=target.columns, dtype=float)
    exposure_items = list(exposures.items())
    if not exposure_items:
        return target.copy()

    for trade_date in target.index:
        y = target.loc[trade_date]
        x_rows = [frame.loc[trade_date] for _, frame in exposure_items]
        valid = y.notna() & np.isfinite(y)
        for row in x_rows:
            valid &= row.notna() & np.isfinite(row)

        if int(valid.sum()) < max(min_valid, len(x_rows) + 2):
            continue

        yv = y[valid].to_numpy(dtype=float)
        xv = np.column_stack([row[valid].to_numpy(dtype=float) for row in x_rows])
        design = np.column_stack([np.ones(len(yv)), xv])
        try:
            beta, *_ = np.linalg.lstsq(design, yv, rcond=None)
        except np.linalg.LinAlgError:
            continue
        residual.loc[trade_date, valid] = yv - design @ beta

    residual.index.name = target.index.name
    residual.columns.name = target.columns.name
    return residual


def _align_frames(frames: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    common_index: Optional[pd.Index] = None
    common_columns: Optional[pd.Index] = None
    for frame in frames.values():
        common_index = frame.index if common_index is None else common_index.intersection(frame.index)
        common_columns = frame.columns if common_columns is None else common_columns.intersection(frame.columns)
    if common_index is None or common_columns is None:
        raise ValueError("No input frames were provided.")
    return {name: frame.loc[common_index, common_columns].sort_index() for name, frame in frames.items()}


def build_base_frames(raw: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """Build the base matrices required by the selected factors.

    Required raw fields:
    - Open, PreClose, AdjOpen, AdjClose, Amount, FloatCap

    Optional raw fields:
    - Universe, Buyable
    """

    required = ["Open", "PreClose", "AdjOpen", "AdjClose", "Amount", "FloatCap"]
    missing = [name for name in required if name not in raw]
    if missing:
        raise KeyError(f"Missing required fields: {missing}")

    aligned = _align_frames({name: raw[name].astype(float) for name in required})
    open_price = aligned["Open"]
    pre_close = aligned["PreClose"]
    adj_open = aligned["AdjOpen"]
    adj_close = aligned["AdjClose"]
    amount = aligned["Amount"]
    float_cap = aligned["FloatCap"]

    overnight = safe_div(open_price, pre_close) - 1.0
    intraday = safe_div(adj_close, adj_open) - 1.0
    turnover = safe_div(amount, float_cap)
    log_float_cap = np.log(float_cap.replace(0, np.nan))

    if "Universe" in raw:
        universe = raw["Universe"].reindex(index=open_price.index, columns=open_price.columns).astype(bool)
    else:
        universe = pd.DataFrame(True, index=open_price.index, columns=open_price.columns)
    if "Buyable" in raw:
        buyable = raw["Buyable"].reindex(index=open_price.index, columns=open_price.columns).astype(bool)
    else:
        buyable = pd.DataFrame(True, index=open_price.index, columns=open_price.columns)

    return {
        "open": open_price,
        "pre_close": pre_close,
        "adj_open": adj_open,
        "adj_close": adj_close,
        "amount": amount,
        "float_cap": float_cap,
        "log_float_cap": log_float_cap,
        "universe": universe,
        "buyable": buyable,
        "overnight": overnight,
        "intraday": intraday,
        "turnover": turnover,
        "turnover_lag1": turnover.shift(1),
        "overnight_20": rolling_sum(overnight, 20),
        "overnight_std_20": rolling_std(overnight, 20),
        "overnight_up_ratio_20": overnight.gt(0).astype(float).rolling(20, min_periods=20).mean(),
        "turnover_20": rolling_mean(turnover, 20),
    }


def load_factor_modules(factor_dir: Path) -> List[FactorModule]:
    modules: List[FactorModule] = []
    for path in sorted(factor_dir.glob("*.py")):
        if path.name.startswith("_") or path.name == "__init__.py":
            continue
        spec = importlib.util.spec_from_file_location(path.stem, path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load factor module: {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        modules.append(_module_to_factor(path, module))
    return modules


def _module_to_factor(path: Path, module: ModuleType) -> FactorModule:
    builder = getattr(module, "build_factor", None)
    if builder is None or not callable(builder):
        raise AttributeError(f"{path} must define callable build_factor(base_frames)")
    return FactorModule(
        name=str(getattr(module, "FACTOR_NAME", path.stem)),
        description=str(getattr(module, "DESCRIPTION", "")),
        path=path,
        builder=builder,
        formula=str(getattr(module, "FORMULA", "")),
        construction=str(getattr(module, "CONSTRUCTION", "")),
        data_status=str(getattr(module, "DATA_STATUS", "")),
        window=int(getattr(module, "WINDOW", 20)),
    )


def compute_factors(
    factor_modules: Iterable[FactorModule],
    base_frames: Dict[str, pd.DataFrame],
) -> Dict[str, pd.DataFrame]:
    return {module.name: module.builder(base_frames) for module in factor_modules}
