#!/usr/bin/env python3
"""Compute the selected eight overnight factors.

Input data are expected as wide matrices: index is trade date, columns are
stock symbols. Each field can be stored as parquet or csv.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict

import pandas as pd

from selected_factor_lib import build_base_frames, load_factor_modules


FIELD_ALIASES = {
    "Open": ["Open", "open"],
    "PreClose": ["PreClose", "pre_close", "preclose"],
    "AdjOpen": ["AdjOpen", "adj_open"],
    "AdjClose": ["AdjClose", "adj_close"],
    "Amount": ["Amount", "amount"],
    "FloatCap": ["FloatCap", "float_cap", "floatcap"],
    "Universe": ["Universe", "universe"],
    "Buyable": ["Buyable", "buyable"],
}


def _read_matrix(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".parquet":
        frame = pd.read_parquet(path)
    elif path.suffix.lower() == ".csv":
        frame = pd.read_csv(path, index_col=0)
    else:
        raise ValueError(f"Unsupported file format: {path}")

    frame.index = pd.Index(frame.index).map(lambda x: int(x) if str(x).isdigit() else x)
    frame = frame.sort_index()
    frame.columns = frame.columns.astype(str)
    return frame


def load_raw_fields(data_dir: Path) -> Dict[str, pd.DataFrame]:
    raw: Dict[str, pd.DataFrame] = {}
    for canonical, aliases in FIELD_ALIASES.items():
        for alias in aliases:
            for suffix in [".parquet", ".csv"]:
                path = data_dir / f"{alias}{suffix}"
                if path.exists():
                    raw[canonical] = _read_matrix(path)
                    break
            if canonical in raw:
                break
    return raw


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute selected overnight factor values.")
    parser.add_argument("--data-dir", type=Path, required=True, help="Directory containing field matrices.")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/selected_overnight_8"))
    parser.add_argument("--factor-dir", type=Path, default=Path(__file__).resolve().parent / "factors")
    parser.add_argument("--compression", type=str, default="zstd", help="Parquet compression, e.g. zstd/snappy/none.")
    args = parser.parse_args()

    raw = load_raw_fields(args.data_dir)
    base_frames = build_base_frames(raw)
    modules = load_factor_modules(args.factor_dir)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    manifest_rows = []
    compression = None if args.compression.lower() == "none" else args.compression
    for module in modules:
        factor = module.builder(base_frames)
        factor.index.name = "trade_date"
        factor.columns.name = "symbol"
        output_path = args.output_dir / f"{module.name}.parquet"
        factor.to_parquet(output_path, compression=compression)

        nonempty = factor.notna().any(axis=1)
        manifest_rows.append(
            {
                "factor": module.name,
                "file": output_path.name,
                "description": module.description,
                "formula": module.formula,
                "construction": module.construction,
                "data_status": module.data_status,
                "window": module.window,
                "rows": int(factor.shape[0]),
                "columns": int(factor.shape[1]),
                "first_nonempty_date": int(factor.index[nonempty].min()) if nonempty.any() else None,
                "last_nonempty_date": int(factor.index[nonempty].max()) if nonempty.any() else None,
            }
        )
        print(f"saved {module.name}: {output_path}")

    manifest = pd.DataFrame(manifest_rows)
    manifest.to_csv(args.output_dir / "manifest.csv", index=False)
    print(f"manifest: {args.output_dir / 'manifest.csv'}")


if __name__ == "__main__":
    main()
