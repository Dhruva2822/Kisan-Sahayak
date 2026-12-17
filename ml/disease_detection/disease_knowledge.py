"""Educational agricultural reference metadata for PlantVillage leaf classes.

Strictly non-prescriptive: provides general disease descriptions, visible symptoms,
cultural/preventive practices, and recommends consulting local agricultural experts.
"""

from typing import Dict, Any

# Specific disease guidance keyed by disease slug (after '___')
_DISEASE_DETAILS: Dict[str, Dict[str, Any]] = {
    "healthy": {
        "description": "The leaf sample appears consistent with healthy foliage without obvious spots, lesions, or mosaic patterns.",
        "symptoms": ["Uniform natural green coloration", "No necrotic lesions, powdery coating, or wilting edges"],
        "preventive_measures": [
            "Maintain balanced irrigation and avoid prolonged leaf wetness.",
            "Monitor fields weekly for early pest or fungal symptoms.",
            "Follow crop rotation and clean field sanitation practices.",
        ],
        "next_steps": [
            "Continue routine crop care and nutrient monitoring.",
            "Keep a visual log if any new spots appear after rain or irrigation.",
        ],
    },
    "Early_blight": {
        "description": "Early blight (commonly associated with Alternaria species) causes dark concentric lesions on older leaves first.",
        "symptoms": [
            "Dark brown to black circular spots with concentric 'target-board' rings",
            "Yellowing halo surrounding older leaf lesions",
            "Gradual defoliation starting from lower leaves",
        ],
        "preventive_measures": [
            "Remove severely affected lower plant debris after harvest.",
            "Use drip or furrow irrigation instead of overhead watering to keep foliage dry.",
            "Maintain adequate spacing for airflow and rotate away from solanaceous crops.",
        ],
        "next_steps": [
            "Inspect neighboring plants in the same row to assess spread.",
            "Consult a local agricultural extension officer or Krishi Vigyan Kendra (KVK) for approved management options.",
        ],
    },
    "Late_blight": {
        "description": "Late blight (oomycete pathogen Phytophthora infestans) spreads rapidly under cool, humid, and rainy conditions.",
        "symptoms": [
            "Irregular water-soaked dark green to brown blotches on leaves",
            "Pale yellow borders or white fuzzy growth on leaf undersides in high humidity",
            "Rapid leaf collapse during wet weather",
        ],
        "preventive_measures": [
            "Avoid excess nitrogen fertilization and ensure good field drainage.",
            "Use certified disease-free seed tubers or transplants.",
            "Monitor closely during cool, cloudy, and humid weather windows.",
        ],
        "next_steps": [
            "Isolate or inspect nearby plots immediately due to fast spread risk.",
            "Contact your local agricultural specialist or KVK promptly for verified field guidance.",
        ],
    },
    "Bacterial_spot": {
        "description": "Bacterial spot affects leaves and fruits, typically favored by warm temperatures and splashing rain.",
        "symptoms": [
            "Small water-soaked dark spots that may turn greasy or necrotic",
            "Yellowing around clustered spots and torn/shot-hole leaf margins",
        ],
        "preventive_measures": [
            "Use clean, pathogen-free seeds and seedlings.",
            "Avoid working in fields while foliage is wet to reduce mechanical spread.",
            "Practice 2–3 year rotation with non-host crops.",
        ],
        "next_steps": [
            "Check stems and fruit for matching spots.",
            "Consult local agronomy support for region-approved management practices.",
        ],
    },
    "Powdery_mildew": {
        "description": "Powdery mildew is a fungal condition forming white powdery patches on upper and lower leaf surfaces.",
        "symptoms": [
            "White or grayish powdery fungal spots on leaves",
            "Leaf curling, yellowing, or stunted young shoots",
        ],
        "preventive_measures": [
            "Improve canopy airflow through proper plant spacing and pruning.",
            "Avoid excessive shade and over-application of nitrogen.",
        ],
        "next_steps": [
            "Assess how much of the canopy is affected.",
            "Seek KVK or extension advice on suitable resistant varieties and safe control methods.",
        ],
    },
    "Leaf_Mold": {
        "description": "Leaf mold thrives in humid environments, especially dense canopies or protected structures.",
        "symptoms": [
            "Pale green to yellowish spots on upper leaf surfaces",
            "Olive-green to velvety brownish mold on the underside of leaves",
        ],
        "preventive_measures": [
            "Increase ventilation and reduce relative humidity around plants.",
            "Water at the root zone early in the day.",
        ],
        "next_steps": [
            "Remove heavily affected lower leaves carefully.",
            "Consult a local horticulture specialist for greenhouse or field humidity management.",
        ],
    },
    "Septoria_leaf_spot": {
        "description": "Septoria leaf spot is a fungal disease producing numerous small circular spots with dark margins.",
        "symptoms": [
            "Small circular spots with gray-white centers and dark brown borders",
            "Lower leaves yellowing and dropping prematurely",
        ],
        "preventive_measures": [
            "Mulch soil surface to reduce rain-splash from soil onto lower leaves.",
            "Rotate crops and clear infected crop residue.",
        ],
        "next_steps": [
            "Monitor lower canopy after rainfall.",
            "Verify symptoms with a local agricultural officer before applying any treatment.",
        ],
    },
    "Common_rust": {
        "description": "Common rust produces reddish-brown pustules on maize leaves during cool-to-moderate moist weather.",
        "symptoms": [
            "Small elongated cinnamon-brown pustules on both upper and lower leaf surfaces",
            "Yellowing around dense pustule clusters",
        ],
        "preventive_measures": [
            "Prefer regionally adapted rust-tolerant hybrids in future seasons.",
            "Monitor early vegetative stages after cool humid nights.",
        ],
        "next_steps": [
            "Check field-wide incidence across multiple plants.",
            "Consult local extension services if upper canopy leaves are heavily affected.",
        ],
    },
    "Northern_Leaf_Blight": {
        "description": "Northern corn leaf blight causes characteristic long cigar-shaped lesions on maize foliage.",
        "symptoms": [
            "Long, elliptical grayish-green to tan lesions parallel to leaf veins",
            "Lesions coalescing into large blighted areas in severe cases",
        ],
        "preventive_measures": [
            "Rotate maize with non-cereal crops and manage infected crop residue.",
            "Select tolerant hybrids suited to your district.",
        ],
        "next_steps": [
            "Inspect ear leaves across the field to estimate severity.",
            "Consult an agronomist or KVK for threshold-based action.",
        ],
    },
}


def format_class_label(raw_label: str) -> Dict[str, Any]:
    """Convert a PlantVillage label (e.g., 'Tomato___Early_blight') into structured info."""
    if "___" in raw_label:
        crop_raw, disease_raw = raw_label.split("___", 1)
    else:
        crop_raw, disease_raw = raw_label, "Unknown"

    crop_name = crop_raw.replace("_", " ").replace(",", "").strip()
    is_healthy = disease_raw.lower() == "healthy"
    disease_name = "Healthy" if is_healthy else disease_raw.replace("_", " ").strip()

    # Match specific details or fall back to general evidence-based disease guidance
    details = _DISEASE_DETAILS.get(disease_raw)
    if details is None:
        if is_healthy:
            details = _DISEASE_DETAILS["healthy"]
        else:
            details = {
                "description": (
                    f"Visual patterns resemble {disease_name} on {crop_name}. "
                    "Environmental stress, nutrient deficiency, or overlapping infections can appear similar."
                ),
                "symptoms": [
                    f"Visible discoloration, spotting, or lesion patterns associated with {disease_name}",
                    "Compare both upper and lower leaf surfaces across multiple plants",
                ],
                "preventive_measures": [
                    "Avoid overhead irrigation during humid periods to reduce leaf wetness.",
                    "Maintain balanced soil nutrition and remove heavily damaged plant debris.",
                    "Practice crop rotation and use certified clean planting material.",
                ],
                "next_steps": [
                    "Take additional photos of nearby leaves in natural daylight.",
                    "Consult your local agricultural extension officer or Krishi Vigyan Kendra (KVK) before applying any chemical inputs.",
                ],
            }

    return {
        "raw_label": raw_label,
        "crop": crop_name,
        "disease": disease_name,
        "health_status": "healthy" if is_healthy else "potentially_diseased",
        "description": details["description"],
        "symptoms": details["symptoms"],
        "preventive_measures": details["preventive_measures"],
        "next_steps": details["next_steps"],
    }
