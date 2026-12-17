"""Leaf disease inference, strict plant/leaf validation, uncertainty gate, and Grad-CAM."""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

from ml.disease_detection.disease_knowledge import format_class_label

CONFIDENCE_THRESHOLD = 0.60
MARGIN_THRESHOLD = 0.15
MIN_DIMENSION = 96
MIN_BLUR_VARIANCE = 30.0
INVALID_IMAGE_MESSAGE = "Please upload a Valid image only"


class ModelUnavailableError(RuntimeError):
    """Raised when the trained disease model artifact is not present."""


class InvalidLeafImageError(ValueError):
    """Raised when the uploaded image is not a valid leaf or plant image."""


def assess_image_quality(image_rgb: np.ndarray) -> Tuple[float, Optional[str]]:
    """Strictly verify that the image depicts a real plant/leaf with sufficient quality."""
    height, width = image_rgb.shape[:2]
    if height < MIN_DIMENSION or width < MIN_DIMENSION:
        return 0.10, INVALID_IMAGE_MESSAGE

    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    mean_brightness = float(np.mean(gray))
    std_contrast = float(np.std(gray))

    if mean_brightness < 22 or mean_brightness > 245 or std_contrast < 12:
        return 0.20, INVALID_IMAGE_MESSAGE

    # 1. Strict green / chlorophyll vegetation detection in HSV + Excess-Green (ExG) index
    hsv = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2HSV)
    # Hue 26..92 in OpenCV HSV corresponds strictly to yellow-green through emerald/teal foliage
    green_hsv_mask = (hsv[:, :, 0] >= 26) & (hsv[:, :, 0] <= 92) & (hsv[:, :, 1] >= 32) & (hsv[:, :, 2] >= 28)

    r = image_rgb[:, :, 0].astype(np.float32)
    g = image_rgb[:, :, 1].astype(np.float32)
    b = image_rgb[:, :, 2].astype(np.float32)
    exg = 2.0 * g - r - b
    exg_mask = (exg > 16.0) & (g > r * 0.95) & (g > b * 1.05)

    green_ratio = float(np.mean(green_hsv_mask))
    exg_ratio = float(np.mean(exg_mask))
    combined_leaf_ratio = float(np.mean(green_hsv_mask | exg_mask))

    # Check center 50% crop for actual leaf/plant subject (prevents portraits in front of green fields)
    ch1, ch2 = height // 4, (3 * height) // 4
    cw1, cw2 = width // 4, (3 * width) // 4
    center_leaf_ratio = float(np.mean((green_hsv_mask | exg_mask)[ch1:ch2, cw1:cw2]))

    # Reject screenshots/documents/white pages (high near-white background + low green)
    near_white_ratio = float(np.mean((r > 225) & (g > 225) & (b > 225)))
    if near_white_ratio > 0.65 and combined_leaf_ratio < 0.18:
        return 0.15, INVALID_IMAGE_MESSAGE

    # Reject portraits / skin-heavy / non-plant scenes
    skin_like_mask = (hsv[:, :, 0] <= 22) & (hsv[:, :, 1] >= 40) & (hsv[:, :, 2] >= 60)
    skin_ratio = float(np.mean(skin_like_mask))
    center_skin_ratio = float(np.mean(skin_like_mask[ch1:ch2, cw1:cw2]))
    if (skin_ratio > 0.20 and center_leaf_ratio < 0.25) or center_skin_ratio > 0.22:
        return 0.15, INVALID_IMAGE_MESSAGE

    # Require genuine plant/leaf presence across the frame and center region
    if combined_leaf_ratio < 0.15 or center_leaf_ratio < 0.15 or (green_ratio < 0.08 and exg_ratio < 0.08):
        return 0.20, INVALID_IMAGE_MESSAGE

    if blur_var < MIN_BLUR_VARIANCE:
        return 0.35, "Image appears blurry. Hold the camera steady and refocus on the leaf."

    blur_score = min(blur_var / 250.0, 1.0)
    contrast_score = min(std_contrast / 65.0, 1.0)
    quality_score = round(
        0.40 * blur_score + 0.25 * contrast_score + 0.35 * min(combined_leaf_ratio * 2.2, 1.0), 3
    )
    return max(0.5, min(quality_score, 1.0)), None


class LeafDiseasePredictor:
    """Loads the trained Keras model and runs CPU inference with Grad-CAM."""

    def __init__(self, model_dir: Path):
        self.model_dir = model_dir
        self._model = None
        self._class_names: Optional[List[str]] = None
        self._metadata: Dict[str, Any] = {}
        self._img_size = 160

    def is_available(self) -> bool:
        return (
            (self.model_dir / "leaf_disease_model.keras").exists()
            and (self.model_dir / "disease_class_labels.json").exists()
        )

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        model_path = self.model_dir / "leaf_disease_model.keras"
        labels_path = self.model_dir / "disease_class_labels.json"
        meta_path = self.model_dir / "disease_model_metadata.json"

        if not model_path.exists() or not labels_path.exists():
            raise ModelUnavailableError(
                "Leaf disease detection model is not trained or installed yet. "
                "Run `python ml/disease_detection/train_disease_models.py` first."
            )

        keras_cache = self.model_dir / ".keras_cache"
        keras_cache.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("KERAS_HOME", str(keras_cache))

        import tensorflow as tf

        self._model = tf.keras.models.load_model(model_path, compile=False)
        self._class_names = json.loads(labels_path.read_text(encoding="utf-8"))
        if meta_path.exists():
            self._metadata = json.loads(meta_path.read_text(encoding="utf-8"))
            self._img_size = int(self._metadata.get("image_size", 160))

    def _generate_gradcam(
        self, img_batch: np.ndarray, class_idx: int, orig_rgb: np.ndarray
    ) -> Optional[np.ndarray]:
        """Compute Grad-CAM heatmap overlay on the original RGB image."""
        import tensorflow as tf

        assert self._model is not None
        try:
            target_layer = None
            nested_model = None
            for layer in reversed(self._model.layers):
                if isinstance(layer, tf.keras.Model) and "mobilenet" in layer.name.lower():
                    nested_model = layer
                    break
                if isinstance(layer, tf.keras.layers.Conv2D):
                    target_layer = layer
                    break

            if nested_model is not None:
                nested_idx = self._model.layers.index(nested_model)
                with tf.GradientTape() as tape:
                    x = tf.keras.applications.mobilenet_v2.preprocess_input(
                        tf.cast(img_batch, tf.float32)
                    )
                    conv_out = nested_model(x, training=False)
                    tape.watch(conv_out)
                    y = conv_out
                    for lyr in self._model.layers[nested_idx + 1 :]:
                        y = lyr(y, training=False)
                    loss = y[:, class_idx]
            elif target_layer is not None:
                grad_model = tf.keras.Model(
                    inputs=self._model.inputs,
                    outputs=[target_layer.output, self._model.output],
                )
                with tf.GradientTape() as tape:
                    conv_out, preds = grad_model(tf.cast(img_batch, tf.float32), training=False)
                    loss = preds[:, class_idx]
            else:
                return None

            grads = tape.gradient(loss, conv_out)
            if grads is None:
                return None
            pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
            conv_map = conv_out[0]
            heatmap = conv_map @ pooled_grads[..., tf.newaxis]
            heatmap = tf.squeeze(heatmap)
            heatmap = tf.maximum(heatmap, 0) / (tf.reduce_max(heatmap) + 1e-8)
            heatmap_np = heatmap.numpy()

            h, w = orig_rgb.shape[:2]
            heatmap_resized = cv2.resize(heatmap_np, (w, h))
            heatmap_uint8 = np.uint8(255 * heatmap_resized)
            colored = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
            colored_rgb = cv2.cvtColor(colored, cv2.COLOR_BGR2RGB)
            overlay = cv2.addWeighted(orig_rgb, 0.58, colored_rgb, 0.42, 0)
            return overlay
        except Exception:
            return None

    def predict(self, image_path: Path, gradcam_output_path: Path) -> Dict[str, Any]:
        """Validate leaf image strictly, run prediction, check uncertainty, and save Grad-CAM."""
        self._ensure_loaded()
        assert self._model is not None and self._class_names is not None

        with Image.open(image_path) as im:
            orig_rgb = np.array(im.convert("RGB"))

        quality_score, quality_issue = assess_image_quality(orig_rgb)
        if quality_issue == INVALID_IMAGE_MESSAGE:
            raise InvalidLeafImageError(INVALID_IMAGE_MESSAGE)
        if quality_issue is not None:
            return {
                "is_inconclusive": True,
                "inconclusive_reason": quality_issue,
                "image_quality_score": quality_score,
                "identified_crop": None,
                "predicted_disease": None,
                "health_status": "inconclusive",
                "confidence_score": None,
                "gradcam_saved": False,
                "model_version": self._metadata.get("model_version", "1.0.0"),
                "details": {
                    "next_steps": [
                        "Retake the photo in bright, indirect daylight with the leaf filling most of the frame.",
                        "Consult a local agricultural specialist if crop distress persists.",
                    ]
                },
            }

        resized = cv2.resize(orig_rgb, (self._img_size, self._img_size), interpolation=cv2.INTER_AREA)
        img_batch = np.expand_dims(resized.astype(np.float32), axis=0)

        probs = self._model.predict(img_batch, verbose=0)[0]
        top_indices = np.argsort(probs)[::-1]
        top1_idx = int(top_indices[0])
        top2_idx = int(top_indices[1]) if len(top_indices) > 1 else top1_idx

        top1_prob = float(probs[top1_idx])
        top2_prob = float(probs[top2_idx])
        margin = top1_prob - top2_prob

        # Normalized Shannon entropy: 0 = completely certain, 1 = uniform noise (non-leaf OOD)
        eps = 1e-10
        entropy = float(-np.sum(probs * np.log(probs + eps)))
        norm_entropy = entropy / float(np.log(len(probs)))
        if top1_prob < CONFIDENCE_THRESHOLD or norm_entropy > 0.60:
            raise InvalidLeafImageError(INVALID_IMAGE_MESSAGE)

        top_candidates = [
            {
                "label": self._class_names[int(idx)],
                "confidence": round(float(probs[int(idx)]), 4),
            }
            for idx in top_indices[:3]
        ]

        gradcam_saved = False
        overlay = self._generate_gradcam(img_batch, top1_idx, orig_rgb)
        if overlay is not None:
            gradcam_output_path.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(overlay).save(gradcam_output_path, format="PNG")
            gradcam_saved = True

        if top1_prob < CONFIDENCE_THRESHOLD or margin < MARGIN_THRESHOLD:
            return {
                "is_inconclusive": True,
                "inconclusive_reason": (
                    f"Prediction confidence ({top1_prob * 100:.1f}%) or class separation is too low "
                    "for a reliable leaf disease identification."
                ),
                "image_quality_score": quality_score,
                "identified_crop": None,
                "predicted_disease": None,
                "health_status": "inconclusive",
                "confidence_score": round(top1_prob, 4),
                "gradcam_saved": gradcam_saved,
                "model_version": self._metadata.get("model_version", "1.0.0"),
                "details": {
                    "top_candidates": top_candidates,
                    "next_steps": [
                        "Upload a closer, sharper image of a single affected leaf.",
                        "Consult a local agricultural extension officer or Krishi Vigyan Kendra (KVK) for visual inspection.",
                    ],
                },
            }

        info = format_class_label(self._class_names[top1_idx])
        return {
            "is_inconclusive": False,
            "inconclusive_reason": None,
            "image_quality_score": quality_score,
            "identified_crop": info["crop"],
            "predicted_disease": info["disease"],
            "health_status": info["health_status"],
            "confidence_score": round(top1_prob, 4),
            "gradcam_saved": gradcam_saved,
            "model_version": self._metadata.get("model_version", "1.0.0"),
            "details": {
                "description": info["description"],
                "symptoms": info["symptoms"],
                "preventive_measures": info["preventive_measures"],
                "next_steps": info["next_steps"],
                "top_candidates": top_candidates,
                "model_name": self._metadata.get("selected_model", "MobileNetV2Transfer"),
            },
        }
