"""Reproducible EDA, training, comparison, and Joblib export for Crop Yield Prediction.

Dataset: Historical Indian Agricultural Crop Yield Dataset (1997-2020, derived from data.gov.in / DES).
Features supported by the dataset and farmer input:
  - Crop (categorical)
  - Season (categorical)
  - State (categorical)
  - Area (hectares, numeric)
  - Annual_Rainfall (mm, numeric)

Prevents data leakage by using a chronological split (train <= 2015, test > 2015).
Excludes 'Coconut' in EDA/modeling because its official unit is nuts/ha rather than tonnes/ha.
Compares LinearRegression, RandomForestRegressor, and HistGradientBoostingRegressor.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT_DIR = Path(__file__).resolve().parents[2]
DATASET_PATH = ROOT_DIR / "datasets" / "raw" / "crop_yield.csv"
TRAINED_MODELS_DIR = ROOT_DIR / "ml" / "trained_models"
EVALUATION_DIR = ROOT_DIR / "ml" / "evaluation"

FEATURE_COLS = ["Crop", "Season", "State", "Area", "Annual_Rainfall"]
CATEGORICAL_COLS = ["Crop", "Season", "State"]
NUMERIC_COLS = ["Area", "Annual_Rainfall"]
TARGET_COL = "Yield"
SPLIT_YEAR = 2015


def run_eda_and_prepare(csv_path: Path) -> tuple[pd.DataFrame, Dict[str, Any]]:
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Yield dataset not found at {csv_path}. Please download crop_yield.csv first."
        )
    raw_df = pd.read_csv(csv_path)
    raw_rows = len(raw_df)
    missing_before = {col: int(raw_df[col].isna().sum()) for col in raw_df.columns}

    df = raw_df.copy()
    for col in CATEGORICAL_COLS:
        df[col] = df[col].astype(str).str.strip()

    # Remove invalid area or negative/missing yield
    df = df[df["Area"] > 0]
    df = df[df[TARGET_COL].notna() & (df[TARGET_COL] >= 0)]

    # Exclude Coconut (reported in nuts/ha rather than metric tonnes/ha)
    coconut_count = int((df["Crop"].str.lower() == "coconut").sum())
    df = df[df["Crop"].str.lower() != "coconut"].copy()

    # Winsorize/filter extreme transcription errors (> 99.8th percentile yield for tonnes/ha crops)
    upper_cap = float(df[TARGET_COL].quantile(0.998))
    outlier_count = int((df[TARGET_COL] > upper_cap).sum())
    df = df[df[TARGET_COL] <= upper_cap].copy()

    crop_benchmarks = (
        df.groupby("Crop")[TARGET_COL]
        .agg(["count", "mean", "median", "min", "max"])
        .round(3)
        .reset_index()
        .to_dict(orient="records")
    )

    eda_summary = {
        "dataset_path": str(csv_path.relative_to(ROOT_DIR)),
        "raw_rows": raw_rows,
        "cleaned_rows": len(df),
        "coconut_rows_excluded_unit_mismatch": coconut_count,
        "extreme_outlier_rows_excluded": outlier_count,
        "year_min": int(df["Crop_Year"].min()),
        "year_max": int(df["Crop_Year"].max()),
        "num_crops": int(df["Crop"].nunique()),
        "num_states": int(df["State"].nunique()),
        "seasons": sorted(df["Season"].unique().tolist()),
        "crops": sorted(df["Crop"].unique().tolist()),
        "states": sorted(df["State"].unique().tolist()),
        "missing_values_raw": missing_before,
        "yield_summary_t_ha": {
            "mean": round(float(df[TARGET_COL].mean()), 3),
            "median": round(float(df[TARGET_COL].median()), 3),
            "std": round(float(df[TARGET_COL].std()), 3),
            "p95": round(float(df[TARGET_COL].quantile(0.95)), 3),
        },
        "crop_benchmarks": crop_benchmarks,
    }
    return df, eda_summary


def build_preprocessor(sparse_output: bool = False) -> ColumnTransformer:
    cat_pipe = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=sparse_output)),
        ]
    )
    num_pipe = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("cat", cat_pipe, CATEGORICAL_COLS),
            ("num", num_pipe, NUMERIC_COLS),
        ]
    )


def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred))
    return {"mae": round(mae, 4), "rmse": round(rmse, 4), "r2": round(r2, 4)}


def main():
    TRAINED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)

    df, eda_summary = run_eda_and_prepare(DATASET_PATH)

    # Chronological train/test split to prevent temporal data leakage
    train_df = df[df["Crop_Year"] <= SPLIT_YEAR].copy()
    test_df = df[df["Crop_Year"] > SPLIT_YEAR].copy()

    X_train = train_df[FEATURE_COLS]
    y_train = train_df[TARGET_COL].values
    X_test = test_df[FEATURE_COLS]
    y_test = test_df[TARGET_COL].values

    print(
        f"Chronological split -> Train (<= {SPLIT_YEAR}): {len(X_train)} rows, "
        f"Test (> {SPLIT_YEAR}): {len(X_test)} rows"
    )

    candidates = {
        "LinearRegression": Pipeline(
            [
                ("preprocessor", build_preprocessor(sparse_output=False)),
                ("regressor", LinearRegression()),
            ]
        ),
        "RandomForestRegressor": Pipeline(
            [
                ("preprocessor", build_preprocessor(sparse_output=False)),
                (
                    "regressor",
                    RandomForestRegressor(
                        n_estimators=120, max_depth=18, min_samples_leaf=3, n_jobs=-1, random_state=42
                    ),
                ),
            ]
        ),
        "GradientBoostingRegressor": Pipeline(
            [
                ("preprocessor", build_preprocessor(sparse_output=False)),
                (
                    "regressor",
                    GradientBoostingRegressor(
                        n_estimators=220, learning_rate=0.08, max_depth=5, random_state=42
                    ),
                ),
            ]
        ),
    }

    results: Dict[str, Dict[str, float]] = {}
    fitted_models: Dict[str, Pipeline] = {}

    for name, pipe in candidates.items():
        print(f"Training {name}...")
        pipe.fit(X_train, y_train)
        preds = np.clip(pipe.predict(X_test), 0.0, None)
        metrics = evaluate_predictions(y_test, preds)
        results[name] = metrics
        fitted_models[name] = pipe
        print(f"  {name} -> MAE: {metrics['mae']}, RMSE: {metrics['rmse']}, R2: {metrics['r2']}")

    best_name = min(results.keys(), key=lambda k: results[k]["rmse"])
    best_pipe = fitted_models[best_name]
    best_metrics = results[best_name]

    # Calibrate empirical residual interval from held-out chronological test set
    test_preds = np.clip(best_pipe.predict(X_test), 0.0, None)
    abs_residuals = np.abs(y_test - test_preds)
    residual_p80 = round(float(np.quantile(abs_residuals, 0.80)), 4)

    # Compute permutation feature importance on held-out test set (original 5 input columns)
    perm = permutation_importance(
        best_pipe, X_test, y_test, n_repeats=5, random_state=42, n_jobs=-1
    )
    importances = sorted(
        [
            {"feature": col, "importance": round(float(imp), 4)}
            for col, imp in zip(FEATURE_COLS, perm.importances_mean)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )

    model_bundle = {
        "pipeline": best_pipe,
        "model_name": best_name,
        "model_version": "1.0.0",
        "feature_cols": FEATURE_COLS,
        "residual_p80_t_ha": residual_p80,
        "feature_importances": importances,
        "supported_crops": eda_summary["crops"],
        "supported_states": eda_summary["states"],
        "supported_seasons": eda_summary["seasons"],
        "crop_benchmarks": {row["Crop"]: row for row in eda_summary["crop_benchmarks"]},
    }

    model_path = TRAINED_MODELS_DIR / "yield_model.joblib"
    joblib.dump(model_bundle, model_path, compress=3)

    eval_payload = {
        "dataset": "crop_yield.csv (Indian States 1997-2020, derived from data.gov.in)",
        "split_strategy": f"Chronological: Train <= {SPLIT_YEAR} ({len(X_train)}), Test > {SPLIT_YEAR} ({len(X_test)})",
        "features_used": FEATURE_COLS,
        "selected_model": best_name,
        "model_version": "1.0.0",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "model_comparison": results,
        "best_model_metrics": best_metrics,
        "residual_p80_t_ha": residual_p80,
        "feature_importances": importances,
    }

    (EVALUATION_DIR / "yield_eda_summary.json").write_text(
        json.dumps(eda_summary, indent=2), encoding="utf-8"
    )
    (EVALUATION_DIR / "yield_evaluation_summary.json").write_text(
        json.dumps(eval_payload, indent=2), encoding="utf-8"
    )
    (TRAINED_MODELS_DIR / "yield_model_metadata.json").write_text(
        json.dumps(
            {
                **eval_payload,
                "supported_crops": eda_summary["crops"],
                "supported_states": eda_summary["states"],
                "supported_seasons": eda_summary["seasons"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nSaved best yield model ({best_name}) to {model_path}")


if __name__ == "__main__":
    main()
