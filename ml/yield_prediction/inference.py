"""Yield prediction inference helper using the saved Joblib pipeline."""

from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import pandas as pd


class YieldModelUnavailableError(RuntimeError):
    """Raised when the trained yield prediction Joblib artifact is missing."""


class CropYieldPredictor:
    """Predicts crop yield (t/ha) and calibrated uncertainty interval."""

    def __init__(self, model_dir: Path):
        self.model_dir = model_dir
        self._bundle: Optional[Dict[str, Any]] = None

    def is_available(self) -> bool:
        return (self.model_dir / "yield_model.joblib").exists()

    def _ensure_loaded(self) -> Dict[str, Any]:
        if self._bundle is not None:
            return self._bundle
        model_path = self.model_dir / "yield_model.joblib"
        if not model_path.exists():
            raise YieldModelUnavailableError(
                "Crop yield prediction model is not trained or installed yet. "
                "Run `python ml/yield_prediction/train_yield_model.py` first."
            )
        self._bundle = joblib.load(model_path)
        return self._bundle

    def get_metadata(self) -> Dict[str, Any]:
        bundle = self._ensure_loaded()
        return {
            "model_name": bundle["model_name"],
            "model_version": bundle["model_version"],
            "supported_crops": bundle["supported_crops"],
            "supported_states": bundle["supported_states"],
            "supported_seasons": bundle["supported_seasons"],
            "feature_cols": bundle["feature_cols"],
        }

    def predict(
        self,
        crop_name: str,
        state: str,
        season: str,
        area_hectares: float,
        rainfall_mm: float,
    ) -> Dict[str, Any]:
        bundle = self._ensure_loaded()
        pipeline = bundle["pipeline"]

        input_df = pd.DataFrame(
            [
                {
                    "Crop": crop_name.strip(),
                    "Season": season.strip(),
                    "State": state.strip(),
                    "Area": float(area_hectares),
                    "Annual_Rainfall": float(rainfall_mm),
                }
            ]
        )
        pred_yield = float(max(0.0, pipeline.predict(input_df)[0]))
        margin = float(bundle.get("residual_p80_t_ha", 0.5))
        low = round(max(0.0, pred_yield - margin), 3)
        high = round(pred_yield + margin, 3)

        pred_yield_rounded = round(pred_yield, 3)
        total_production = round(pred_yield_rounded * float(area_hectares), 3)

        benchmark = bundle.get("crop_benchmarks", {}).get(crop_name.strip())
        historical_avg = benchmark["mean"] if benchmark else None

        insights: List[str] = []
        if crop_name.strip() not in bundle["supported_crops"]:
            insights.append(
                f"'{crop_name}' was not directly in the training dataset vocabulary; prediction uses general seasonal/rainfall patterns and has higher uncertainty."
            )
        if state.strip() not in bundle["supported_states"]:
            insights.append(
                f"'{state}' was not directly in the training dataset; regional effects may differ locally."
            )
        if historical_avg is not None:
            diff = pred_yield_rounded - historical_avg
            if diff >= 0.2:
                insights.append(
                    f"Estimated yield ({pred_yield_rounded} t/ha) is above the historical dataset mean ({historical_avg} t/ha) for {crop_name}."
                )
            elif diff <= -0.2:
                insights.append(
                    f"Estimated yield ({pred_yield_rounded} t/ha) is below the historical dataset mean ({historical_avg} t/ha) for {crop_name}; check soil fertility and rainfall timing."
                )
            else:
                insights.append(
                    f"Estimated yield ({pred_yield_rounded} t/ha) aligns closely with the historical dataset mean ({historical_avg} t/ha)."
                )
        insights.append(
            "Good seed selection, balanced NPK/micronutrient management, and timely weed/water control strongly influence actual harvest outcomes."
        )

        return {
            "predicted_yield_t_ha": pred_yield_rounded,
            "predicted_production_tonnes": total_production,
            "uncertainty_low_t_ha": low,
            "uncertainty_high_t_ha": high,
            "historical_dataset_avg_t_ha": historical_avg,
            "model_name": bundle["model_name"],
            "model_version": bundle["model_version"],
            "feature_importances": bundle.get("feature_importances", []),
            "insights": insights,
        }
