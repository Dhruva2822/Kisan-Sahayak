"""Verified ICAR Soil Health Card (SHC) reference ranges and agronomic interpretation."""

from typing import Any, Dict, List, Optional, Tuple

SOIL_PARAMETER_SPECS: Dict[str, Dict[str, Any]] = {
    "pH": {
        "display_name": "Soil pH",
        "unit": "pH",
        "min_optimal": 6.5,
        "max_optimal": 7.5,
        "plausible_min": 3.0,
        "plausible_max": 10.5,
        "low_advice": "Soil is acidic. Incorporate agricultural lime or dolomite as advised after soil testing to improve nutrient availability.",
        "high_advice": "Soil is alkaline. Apply gypsum (if sodic) and organic compost/green manure to gradually buffer soil pH.",
    },
    "Nitrogen": {
        "display_name": "Nitrogen (N)",
        "unit": "kg/ha",
        "min_optimal": 280.0,
        "max_optimal": 560.0,
        "plausible_min": 10.0,
        "plausible_max": 2000.0,
        "low_advice": "Nitrogen is low. Incorporate farmyard manure, legume crop rotation, or split nitrogen applications aligned to crop growth stages.",
        "high_advice": "Nitrogen is high. Avoid excess urea/nitrogen application to prevent lodging and pest susceptibility.",
    },
    "Phosphorus": {
        "display_name": "Phosphorus (P)",
        "unit": "kg/ha",
        "min_optimal": 10.0,
        "max_optimal": 25.0,
        "plausible_min": 0.5,
        "plausible_max": 500.0,
        "low_advice": "Phosphorus is low. Apply organic compost/rock phosphate or basal phosphorus near the root zone as recommended by local agronomy.",
        "high_advice": "Phosphorus is already sufficient/high; skip extra phosphate fertilizers this season.",
    },
    "Potassium": {
        "display_name": "Potassium (K)",
        "unit": "kg/ha",
        "min_optimal": 108.0,
        "max_optimal": 280.0,
        "plausible_min": 10.0,
        "plausible_max": 2000.0,
        "low_advice": "Potassium is low. Return crop residues/ash compost and consider potash supplementation based on crop demand.",
        "high_advice": "Potassium is high; avoid excess potash applications.",
    },
    "Organic Carbon": {
        "display_name": "Organic Carbon (OC)",
        "unit": "%",
        "min_optimal": 0.50,
        "max_optimal": 0.75,
        "plausible_min": 0.02,
        "plausible_max": 10.0,
        "low_advice": "Organic carbon is low. Add well-decomposed FYM, vermicompost, mulching, or green manuring (Dhaincha/Sunhemp).",
        "high_advice": "Organic carbon is rich, supporting good microbial activity and moisture retention.",
    },
    "Electrical Conductivity": {
        "display_name": "Electrical Conductivity (EC)",
        "unit": "dS/m",
        "min_optimal": 0.0,
        "max_optimal": 1.0,
        "plausible_min": 0.01,
        "plausible_max": 20.0,
        "low_advice": "Electrical conductivity is within safe non-saline limits.",
        "high_advice": "Elevated salinity detected (EC > 1.0 dS/m). Improve drainage, leach salts with good quality water, and prefer salt-tolerant crops.",
    },
    "Soil Moisture": {
        "display_name": "Soil Moisture",
        "unit": "%",
        "min_optimal": 20.0,
        "max_optimal": 60.0,
        "plausible_min": 1.0,
        "plausible_max": 100.0,
        "low_advice": "Moisture is low. Schedule irrigation and apply organic mulching to reduce evaporation.",
        "high_advice": "Moisture is very high; ensure proper field drainage to prevent root hypoxia.",
    },
    "Sulphur": {
        "display_name": "Sulphur (S)",
        "unit": "ppm",
        "min_optimal": 10.0,
        "max_optimal": 20.0,
        "plausible_min": 0.5,
        "plausible_max": 300.0,
        "low_advice": "Sulphur is deficient (< 10 ppm). Especially important for oilseeds and pulses; consult KVK for gypsum or elemental sulphur guidance.",
        "high_advice": "Sulphur levels are adequate to high.",
    },
    "Zinc": {
        "display_name": "Zinc (Zn)",
        "unit": "ppm",
        "min_optimal": 0.6,
        "max_optimal": 2.0,
        "plausible_min": 0.05,
        "plausible_max": 50.0,
        "low_advice": "Zinc is deficient (< 0.6 ppm). Common in paddy and maize soils; seek local agronomy advice on chelated or sulphate zinc correction.",
        "high_advice": "Zinc levels are sufficient.",
    },
    "Iron": {
        "display_name": "Iron (Fe)",
        "unit": "ppm",
        "min_optimal": 4.5,
        "max_optimal": 10.0,
        "plausible_min": 0.1,
        "plausible_max": 200.0,
        "low_advice": "Available iron is low (< 4.5 ppm). High pH calcareous soils often lock iron; organic matter additions help mobilize Fe.",
        "high_advice": "Iron levels are sufficient.",
    },
    "Boron": {
        "display_name": "Boron (B)",
        "unit": "ppm",
        "min_optimal": 0.5,
        "max_optimal": 1.5,
        "plausible_min": 0.02,
        "plausible_max": 20.0,
        "low_advice": "Boron is deficient (< 0.5 ppm). Important for flowering and fruit set; consult soil specialist before applying borax due to narrow toxicity margin.",
        "high_advice": "Boron is elevated; avoid boron-containing fertilizers as excess boron can cause leaf burn.",
    },
}

CROP_SUITABILITY_RULES: List[Dict[str, Any]] = [
    {"crop": "Rice (Paddy)", "ph": (5.5, 7.5), "ec_max": 2.0, "soils": ["Clay Loam", "Alluvial", "Black Cotton", "Loamy"]},
    {"crop": "Maize", "ph": (5.8, 7.5), "ec_max": 1.7, "soils": ["Red Loamy", "Alluvial", "Sandy Loam", "Loamy"]},
    {"crop": "Cotton", "ph": (6.0, 8.2), "ec_max": 4.0, "soils": ["Black Cotton", "Clay Loam", "Alluvial"]},
    {"crop": "Groundnut", "ph": (6.0, 7.2), "ec_max": 1.5, "soils": ["Sandy Loam", "Red Loamy", "Loamy"]},
    {"crop": "Wheat", "ph": (6.0, 7.8), "ec_max": 3.0, "soils": ["Alluvial", "Clay Loam", "Loamy"]},
    {"crop": "Pulses (Redgram / Chickpea)", "ph": (6.0, 7.8), "ec_max": 1.5, "soils": ["Red Loamy", "Black Cotton", "Sandy Loam"]},
    {"crop": "Tomato / Chilli", "ph": (6.0, 7.2), "ec_max": 1.5, "soils": ["Red Loamy", "Sandy Loam", "Loamy"]},
    {"crop": "Sorghum / Millets", "ph": (5.5, 8.5), "ec_max": 3.5, "soils": ["Red Loamy", "Black Cotton", "Sandy Loam", "Laterite"]},
]


def classify_parameter(name: str, value: Optional[float]) -> Tuple[str, Optional[float], Optional[float]]:
    """Classify a normalized numeric soil parameter into low / optimal / high / missing."""
    spec = SOIL_PARAMETER_SPECS.get(name)
    if spec is None:
        return "missing", None, None
    if value is None:
        return "missing", spec["min_optimal"], spec["max_optimal"]
    if value < spec["min_optimal"]:
        return "low", spec["min_optimal"], spec["max_optimal"]
    if value > spec["max_optimal"]:
        return "high", spec["min_optimal"], spec["max_optimal"]
    return "optimal", spec["min_optimal"], spec["max_optimal"]


def assess_soil_health(
    parameters: List[Dict[str, Any]],
    soil_type: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate structured soil health summary, deficiencies, suitability, and guidance."""
    by_name = {p["parameter_name"]: p for p in parameters}
    deficiencies: List[str] = []
    elevated: List[str] = []
    recommendations: List[str] = []
    available_count = 0

    for name, spec in SOIL_PARAMETER_SPECS.items():
        item = by_name.get(name)
        if not item or item.get("normalized_value") is None:
            continue
        available_count += 1
        status = item["status"]
        if status == "low":
            deficiencies.append(spec["display_name"])
            recommendations.append(spec["low_advice"])
        elif status == "high":
            elevated.append(spec["display_name"])
            recommendations.append(spec["high_advice"])

    if available_count == 0:
        overall = "Incomplete (No Parameters Extracted)"
    elif len(deficiencies) == 0 and len(elevated) == 0:
        overall = "Balanced / Good"
    elif len(deficiencies) <= 2 and len(elevated) <= 1:
        overall = "Moderate (Targeted Amendments Needed)"
    else:
        overall = "Needs Soil Correction"

    ph_val = by_name.get("pH", {}).get("normalized_value")
    ec_val = by_name.get("Electrical Conductivity", {}).get("normalized_value")

    suitable_crops: List[str] = []
    for rule in CROP_SUITABILITY_RULES:
        ph_ok = True if ph_val is None else (rule["ph"][0] <= ph_val <= rule["ph"][1])
        ec_ok = True if ec_val is None else (ec_val <= rule["ec_max"])
        soil_ok = True if not soil_type else any(s.lower() in soil_type.lower() for s in rule["soils"])
        if ph_ok and ec_ok and soil_ok:
            suitable_crops.append(rule["crop"])

    if not suitable_crops:
        suitable_crops = ["Salt/pH-tolerant Millets or Green Manure (after consulting local soil lab)"]

    if available_count < 4:
        recommendations.append(
            "Several laboratory parameters were unavailable in this report. Upload a complete Soil Health Card or test missing nutrients at your district soil laboratory."
        )

    recommendations.append(
        "Discuss exact fertilizer dosages with your local agricultural extension officer or Krishi Vigyan Kendra (KVK)."
    )

    return {
        "overall_health_status": overall,
        "available_parameters_count": available_count,
        "total_supported_parameters": len(SOIL_PARAMETER_SPECS),
        "deficiencies": deficiencies,
        "elevated_parameters": elevated,
        "suitable_crops": suitable_crops,
        "recommendations": recommendations,
    }
