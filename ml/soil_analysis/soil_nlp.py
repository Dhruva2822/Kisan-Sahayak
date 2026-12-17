"""NLP, PyMuPDF, and Tesseract OCR extraction pipeline for agricultural soil reports."""

import os
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import pymupdf
import pytesseract
from PIL import Image

from ml.soil_analysis.reference_ranges import (
    SOIL_PARAMETER_SPECS,
    assess_soil_health,
    classify_parameter,
)

INVALID_SOIL_REPORT_MESSAGE = "Please upload valid soil report only"


class InvalidSoilReportError(ValueError):
    """Raised when uploaded file/text is not a valid agricultural soil report."""


SOIL_CONTEXT_KEYWORDS = (
    "soil",
    "ph",
    "nitrogen",
    "phosphorus",
    "phosphorous",
    "potassium",
    "potash",
    "organic carbon",
    "electrical conductivity",
    "soil health",
    "kg/ha",
    "ppm",
    "ds/m",
    "npk",
    "micronutrient",
    "sulphur",
    "sulfur",
    "zinc",
    "boron",
    "moisture",
)

# Configure Tesseract binary if not already on PATH
def configure_tesseract(custom_cmd: str = "") -> bool:
    if custom_cmd and Path(custom_cmd).exists():
        pytesseract.pytesseract.tesseract_cmd = custom_cmd
        return True
    if shutil.which("tesseract"):
        return True
    common_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
    ]
    for candidate in common_paths:
        if Path(candidate).exists():
            pytesseract.pytesseract.tesseract_cmd = candidate
            return True
    return False


_SPACY_NLP = None


def _get_spacy_nlp():
    global _SPACY_NLP
    if _SPACY_NLP is not None:
        return _SPACY_NLP
    try:
        import spacy

        try:
            _SPACY_NLP = spacy.load("en_core_web_sm")
        except OSError:
            _SPACY_NLP = spacy.blank("en")
    except Exception:
        _SPACY_NLP = None
    return _SPACY_NLP


# Regex patterns for extracting soil parameter values + optional units
PARAMETER_PATTERNS: Dict[str, List[str]] = {
    "pH": [
        r"\b(?:soil\s*)?p\s*h(?:\s*\(1[:\s]*2(?:\.5)?\))?\s*[:=\-]?\s*(\d+(?:\.\d+)?)",
    ],
    "Nitrogen": [
        r"\b(?:available\s*)?(?:nitrogen|n(?:\s*\(n\))?)\b\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(kg/ha|kg\s*ha-1|ppm|mg/kg|%|mg/100g)?",
    ],
    "Phosphorus": [
        r"\b(?:available\s*)?(?:phosphorus|phosphorous|p2o5|p(?:\s*\(p\))?)\b\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(kg/ha|kg\s*ha-1|ppm|mg/kg|%|mg/100g)?",
    ],
    "Potassium": [
        r"\b(?:available\s*)?(?:potassium|potash|k2o|k(?:\s*\(k\))?)\b\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(kg/ha|kg\s*ha-1|ppm|mg/kg|%|mg/100g)?",
    ],
    "Organic Carbon": [
        r"\b(?:organic\s*carbon|o\.?\s*c\.?|oc)\b\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(%|g/kg)?",
    ],
    "Electrical Conductivity": [
        r"\b(?:electrical\s*conductivity|e\.?\s*c\.?|ec)\b\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(dS/m|ds/m|mS/cm|ms/cm|uS/cm|µS/cm)?",
    ],
    "Soil Moisture": [
        r"\b(?:soil\s*moisture|moisture(?:\s*content)?)\b\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(%)?",
    ],
    "Sulphur": [
        r"\b(?:available\s*)?(?:sulphur|sulfur|s(?:\s*\(s\))?)\b\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(ppm|mg/kg|kg/ha)?",
    ],
    "Zinc": [
        r"\b(?:available\s*)?(?:zinc|zn)\b\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(ppm|mg/kg|kg/ha)?",
    ],
    "Iron": [
        r"\b(?:available\s*)?(?:iron|fe)\b\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(ppm|mg/kg|kg/ha)?",
    ],
    "Boron": [
        r"\b(?:available\s*)?(?:boron|b(?:\s*\(b\))?)\b\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(ppm|mg/kg|kg/ha)?",
    ],
}

SOIL_TYPE_PATTERN = re.compile(
    r"(?:soil\s*type|texture)\s*[:=\-]?\s*([A-Za-z][A-Za-z\s]{2,40})",
    re.IGNORECASE,
)

KNOWN_SOIL_TYPES = [
    "Red Loamy",
    "Black Cotton",
    "Alluvial",
    "Sandy Loam",
    "Clay Loam",
    "Laterite",
    "Vertisol",
    "Loamy",
    "Sandy",
    "Clay",
]


def preprocess_image_for_ocr(image_bgr: np.ndarray) -> np.ndarray:
    """Enhance scanned/photographed soil report contrast for OCR."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    if max(h, w) < 1200:
        scale = 1200.0 / max(h, w)
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    denoised = cv2.fastNlMeansDenoising(gray, h=10)
    thresh = cv2.adaptiveThreshold(
        denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10
    )
    return thresh


def run_ocr_on_image(image_bgr: np.ndarray, tesseract_cmd: str = "") -> Tuple[str, Optional[float]]:
    """Run Tesseract OCR and compute average word confidence."""
    if not configure_tesseract(tesseract_cmd):
        raise RuntimeError(
            "Tesseract OCR binary is not installed or not found on PATH. "
            "Install Tesseract OCR or paste the soil report text manually."
        )
    processed = preprocess_image_for_ocr(image_bgr)
    pil_img = Image.fromarray(processed)
    data = pytesseract.image_to_data(pil_img, output_type=pytesseract.Output.DICT)
    words = []
    confs = []
    for txt, conf in zip(data.get("text", []), data.get("conf", [])):
        clean_txt = (txt or "").strip()
        if clean_txt:
            words.append(clean_txt)
            try:
                c_val = float(conf)
                if c_val >= 0:
                    confs.append(c_val)
            except (TypeError, ValueError):
                pass
    text = pytesseract.image_to_string(pil_img)
    avg_conf = round(float(np.mean(confs)) / 100.0, 3) if confs else None
    return text, avg_conf


def extract_text_from_file(file_path: Path, tesseract_cmd: str = "") -> Tuple[str, Optional[float], str]:
    """Extract text from PDF (PyMuPDF + OCR fallback) or Image (OpenCV + Tesseract OCR)."""
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        text_parts: List[str] = []
        ocr_confs: List[float] = []
        with pymupdf.open(file_path) as doc:
            for page in doc:
                page_text = page.get_text("text").strip()
                if len(page_text) >= 25:
                    text_parts.append(page_text)
                else:
                    # Scanned PDF page -> render at 220 DPI and run OCR
                    pix = page.get_pixmap(dpi=220)
                    img_arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
                        pix.height, pix.width, pix.n
                    )
                    if pix.n == 4:
                        img_bgr = cv2.cvtColor(img_arr, cv2.COLOR_RGBA2BGR)
                    elif pix.n == 3:
                        img_bgr = cv2.cvtColor(img_arr, cv2.COLOR_RGB2BGR)
                    else:
                        img_bgr = cv2.cvtColor(img_arr, cv2.COLOR_GRAY2BGR)
                    ocr_txt, conf = run_ocr_on_image(img_bgr, tesseract_cmd=tesseract_cmd)
                    text_parts.append(ocr_txt)
                    if conf is not None:
                        ocr_confs.append(conf)
        combined = "\n".join(text_parts).strip()
        avg_conf = round(float(np.mean(ocr_confs)), 3) if ocr_confs else None
        return combined, avg_conf, "pdf"

    # Image input (JPG / PNG)
    img_bgr = cv2.imread(str(file_path))
    if img_bgr is None:
        raise ValueError("Unable to decode the uploaded soil report image.")
    text, conf = run_ocr_on_image(img_bgr, tesseract_cmd=tesseract_cmd)
    return text.strip(), conf, "image"


def normalize_unit(param_name: str, value: float, raw_unit: Optional[str]) -> Tuple[float, str, bool]:
    """Normalize extracted measurement units to ICAR standard units."""
    default_unit = SOIL_PARAMETER_SPECS[param_name]["unit"]
    unit = (raw_unit or "").strip().lower().replace(" ", "")
    uncertain_unit = False

    if param_name in ("Nitrogen", "Phosphorus", "Potassium"):
        if unit in ("", "kg/ha", "kgha-1"):
            return round(value, 2), "kg/ha", False
        if unit in ("ppm", "mg/kg"):
            return round(value * 2.24, 2), "kg/ha", False
        if unit == "mg/100g":
            return round(value * 22.4, 2), "kg/ha", False
        return round(value, 2), raw_unit or default_unit, True

    if param_name == "Organic Carbon":
        if unit in ("", "%"):
            return round(value, 3), "%", False
        if unit == "g/kg":
            return round(value / 10.0, 3), "%", False
        return round(value, 3), raw_unit or default_unit, True

    if param_name == "Electrical Conductivity":
        if unit in ("", "ds/m", "ms/cm"):
            return round(value, 3), "dS/m", False
        if unit in ("us/cm", "µs/cm"):
            return round(value / 1000.0, 3), "dS/m", False
        return round(value, 3), raw_unit or default_unit, True

    if param_name in ("Sulphur", "Zinc", "Iron", "Boron"):
        if unit in ("", "ppm", "mg/kg"):
            return round(value, 3), "ppm", False
        if unit == "kg/ha":
            return round(value / 2.24, 3), "ppm", False
        return round(value, 3), raw_unit or default_unit, True

    return round(value, 2), default_unit, uncertain_unit


def clean_report_text(raw_text: str) -> str:
    """Normalize whitespace and common OCR character confusions."""
    text = raw_text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def extract_soil_parameters_from_text(
    raw_text: str,
    ocr_confidence: Optional[float] = None,
) -> Dict[str, Any]:
    """Run spaCy + regex extraction, unit normalization, and ICAR validation."""
    cleaned = clean_report_text(raw_text)

    # Run spaCy sentence/token pass to normalize line chunks and detect quantities
    nlp = _get_spacy_nlp()
    sentences = [cleaned]
    if nlp is not None and cleaned:
        doc = nlp(cleaned)
        if doc.has_annotation("SENT_START"):
            sentences = [sent.text for sent in doc.sents]

    extracted_params: List[Dict[str, Any]] = []
    needs_manual_review = ocr_confidence is not None and ocr_confidence < 0.72

    for param_name, spec in SOIL_PARAMETER_SPECS.items():
        patterns = PARAMETER_PATTERNS.get(param_name, [])
        matched_raw_val: Optional[str] = None
        matched_unit: Optional[str] = None
        numeric_val: Optional[float] = None

        for pat in patterns:
            regex = re.compile(pat, re.IGNORECASE)
            # Search sentence-by-sentence first, then full text
            match = None
            for chunk in sentences + [cleaned]:
                match = regex.search(chunk)
                if match:
                    break
            if match:
                matched_raw_val = match.group(1)
                if match.lastindex and match.lastindex >= 2:
                    matched_unit = match.group(2)
                try:
                    numeric_val = float(matched_raw_val)
                except ValueError:
                    numeric_val = None
                break

        uncertain_flag = False
        normalized_val: Optional[float] = None
        final_unit = spec["unit"]

        if numeric_val is not None:
            normalized_val, final_unit, unit_uncertain = normalize_unit(
                param_name, numeric_val, matched_unit
            )
            if (
                normalized_val < spec["plausible_min"]
                or normalized_val > spec["plausible_max"]
                or unit_uncertain
                or (ocr_confidence is not None and ocr_confidence < 0.72)
            ):
                uncertain_flag = True
                needs_manual_review = True

        status, ref_min, ref_max = classify_parameter(param_name, normalized_val)
        extracted_params.append(
            {
                "parameter_name": param_name,
                "raw_value": f"{matched_raw_val} {matched_unit or ''}".strip() if matched_raw_val else None,
                "normalized_value": normalized_val,
                "unit": final_unit,
                "status": status,
                "reference_min": ref_min,
                "reference_max": ref_max,
                "uncertain_ocr_flag": uncertain_flag,
                "farmer_verified": False,
            }
        )

    # Extract Soil Type
    soil_type: Optional[str] = None
    st_match = SOIL_TYPE_PATTERN.search(cleaned)
    if st_match:
        candidate = st_match.group(1).strip().split("\n")[0].strip()
        for known in KNOWN_SOIL_TYPES:
            if known.lower() in candidate.lower():
                soil_type = known
                break
        if soil_type is None and 3 <= len(candidate) <= 35:
            soil_type = candidate.title()
    else:
        for known in KNOWN_SOIL_TYPES:
            if re.search(rf"\b{re.escape(known)}\b", cleaned, re.IGNORECASE):
                soil_type = known
                break

    assessment = assess_soil_health(extracted_params, soil_type=soil_type)
    available_count = assessment["available_parameters_count"]
    lowered = cleaned.lower()
    has_soil_context = any(kw in lowered for kw in SOIL_CONTEXT_KEYWORDS)

    if available_count == 0 or (available_count == 1 and not has_soil_context):
        raise InvalidSoilReportError(INVALID_SOIL_REPORT_MESSAGE)

    return {
        "cleaned_text": cleaned,
        "soil_type": soil_type,
        "ocr_confidence": ocr_confidence,
        "needs_manual_review": needs_manual_review,
        "parameters": extracted_params,
        "assessment": assessment,
    }


def analyze_manual_parameters(
    values: Dict[str, Optional[float]],
    soil_type: Optional[str] = None,
) -> Dict[str, Any]:
    """Build structured soil health analysis directly from farmer-entered values."""
    params: List[Dict[str, Any]] = []
    for param_name, spec in SOIL_PARAMETER_SPECS.items():
        val = values.get(param_name)
        status, ref_min, ref_max = classify_parameter(param_name, val)
        params.append(
            {
                "parameter_name": param_name,
                "raw_value": str(val) if val is not None else None,
                "normalized_value": round(float(val), 3) if val is not None else None,
                "unit": spec["unit"],
                "status": status,
                "reference_min": ref_min,
                "reference_max": ref_max,
                "uncertain_ocr_flag": False,
                "farmer_verified": True,
            }
        )
    assessment = assess_soil_health(params, soil_type=soil_type)
    if assessment["available_parameters_count"] == 0:
        raise InvalidSoilReportError(INVALID_SOIL_REPORT_MESSAGE)
    return {
        "cleaned_text": None,
        "soil_type": soil_type,
        "ocr_confidence": None,
        "needs_manual_review": False,
        "parameters": params,
        "assessment": assessment,
    }
