"""Reproducible training and evaluation script for PlantVillage leaf disease models.

Loads the official PlantVillage dataset (spMohanty/PlantVillage-Dataset `raw/color`
directory, CC0 1.0 Public Domain) across all 38 classes.
Trains and compares:
1. Baseline custom Convolutional Neural Network (CNN)
2. Transfer Learning model using MobileNetV2

Prevents data leakage via image MD5 deduplication and deterministic stratified splits
(70% train / 15% validation / 15% test). Saves model artifacts, class labels, and
genuine evaluation metrics (accuracy, precision, recall, F1, confusion matrix).
"""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import tensorflow as tf
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split

ROOT_DIR = Path(__file__).resolve().parents[2]
TRAINED_MODELS_DIR = ROOT_DIR / "ml" / "trained_models"
EVALUATION_DIR = ROOT_DIR / "ml" / "evaluation"
DATASET_COLOR_DIR = ROOT_DIR / "datasets" / "plant_village" / "raw" / "color"

IMG_SIZE = 160
SEED = 42


def set_reproducibility(seed: int = SEED) -> None:
    np.random.seed(seed)
    tf.random.set_seed(seed)


def load_deduplicated_plantvillage(
    dataset_dir: Path = DATASET_COLOR_DIR,
    max_per_class: int = 250,
) -> Tuple[np.ndarray, np.ndarray, List[str]]:
    """Load PlantVillage images from class subdirectories, deduplicate bytes, and balance."""
    if not dataset_dir.exists():
        raise FileNotFoundError(
            f"PlantVillage dataset directory not found at {dataset_dir}. "
            "Clone spMohanty/PlantVillage-Dataset (raw/color) into datasets/plant_village first."
        )

    class_dirs = sorted([p for p in dataset_dir.iterdir() if p.is_dir()])
    class_names = [p.name for p in class_dirs]
    if not class_names:
        raise RuntimeError(f"No class subdirectories found in {dataset_dir}.")

    images_list: List[np.ndarray] = []
    labels_list: List[int] = []
    seen_hashes = set()
    duplicates_removed = 0

    for label_idx, class_dir in enumerate(class_dirs):
        img_files = sorted(
            [
                f
                for f in class_dir.iterdir()
                if f.is_file() and f.suffix.lower() in {".jpg", ".jpeg", ".png"}
            ]
        )
        kept = 0
        for img_path in img_files:
            if max_per_class > 0 and kept >= max_per_class:
                break
            raw_bytes = img_path.read_bytes()
            img_hash = hashlib.md5(raw_bytes).hexdigest()
            if img_hash in seen_hashes:
                duplicates_removed += 1
                continue
            seen_hashes.add(img_hash)

            with Image.open(img_path) as im:
                rgb = im.convert("RGB").resize((IMG_SIZE, IMG_SIZE), Image.Resampling.BILINEAR)
                images_list.append(np.array(rgb, dtype=np.uint8))
                labels_list.append(label_idx)
                kept += 1

    X = np.stack(images_list, axis=0)
    y = np.array(labels_list, dtype=np.int32)
    print(
        f"Loaded {len(X)} unique images across {len(class_names)} classes "
        f"(duplicates removed: {duplicates_removed})."
    )
    return X, y, class_names


def _augment_batch(images: tf.Tensor, labels: tf.Tensor) -> Tuple[tf.Tensor, tf.Tensor]:
    images = tf.image.random_flip_left_right(images)
    images = tf.image.random_flip_up_down(images)
    images = tf.image.random_brightness(images, max_delta=18.0)
    images = tf.clip_by_value(images, 0.0, 255.0)
    return images, labels


def make_tf_dataset(
    X: np.ndarray, y: np.ndarray, batch_size: int, training: bool
) -> tf.data.Dataset:
    ds = tf.data.Dataset.from_tensor_slices((X.astype(np.float32), y))
    if training:
        ds = ds.shuffle(buffer_size=min(len(X), 4096), seed=SEED, reshuffle_each_iteration=True)
    ds = ds.batch(batch_size)
    if training:
        ds = ds.map(_augment_batch, num_parallel_calls=tf.data.AUTOTUNE)
    ds = ds.prefetch(tf.data.AUTOTUNE)
    return ds


def build_baseline_cnn(num_classes: int) -> tf.keras.Model:
    inputs = tf.keras.Input(shape=(IMG_SIZE, IMG_SIZE, 3))
    x = tf.keras.layers.Rescaling(1.0 / 255.0)(inputs)

    for filters in (32, 64, 128):
        x = tf.keras.layers.Conv2D(filters, 3, padding="same", activation="relu")(x)
        x = tf.keras.layers.BatchNormalization()(x)
        x = tf.keras.layers.MaxPooling2D()(x)

    x = tf.keras.layers.Conv2D(160, 3, padding="same", activation="relu", name="last_conv")(x)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.3)(x)
    x = tf.keras.layers.Dense(160, activation="relu")(x)
    outputs = tf.keras.layers.Dense(num_classes, activation="softmax")(x)

    model = tf.keras.Model(inputs, outputs, name="BaselineCNN")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def build_mobilenetv2_model(num_classes: int) -> Tuple[tf.keras.Model, tf.keras.Model]:
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(IMG_SIZE, IMG_SIZE, 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    inputs = tf.keras.Input(shape=(IMG_SIZE, IMG_SIZE, 3))
    x = tf.keras.applications.mobilenet_v2.preprocess_input(inputs)
    x = base_model(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.3)(x)
    x = tf.keras.layers.Dense(256, activation="relu")(x)
    x = tf.keras.layers.Dropout(0.2)(x)
    outputs = tf.keras.layers.Dense(num_classes, activation="softmax")(x)

    model = tf.keras.Model(inputs, outputs, name="MobileNetV2Transfer")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model, base_model


def evaluate_model(
    model: tf.keras.Model,
    test_ds: tf.data.Dataset,
    y_test: np.ndarray,
    class_names: List[str],
) -> Dict:
    probs = model.predict(test_ds, verbose=0)
    y_pred = np.argmax(probs, axis=1)

    acc = float(accuracy_score(y_test, y_pred))
    prec_macro, rec_macro, f1_macro, _ = precision_recall_fscore_support(
        y_test, y_pred, average="macro", zero_division=0
    )
    prec_weighted, rec_weighted, f1_weighted, _ = precision_recall_fscore_support(
        y_test, y_pred, average="weighted", zero_division=0
    )
    cm = confusion_matrix(y_test, y_pred).tolist()
    report = classification_report(
        y_test, y_pred, target_names=class_names, output_dict=True, zero_division=0
    )
    return {
        "accuracy": round(acc, 4),
        "precision_macro": round(float(prec_macro), 4),
        "recall_macro": round(float(rec_macro), 4),
        "f1_macro": round(float(f1_macro), 4),
        "precision_weighted": round(float(prec_weighted), 4),
        "recall_weighted": round(float(rec_weighted), 4),
        "f1_weighted": round(float(f1_weighted), 4),
        "confusion_matrix": cm,
        "per_class_report": report,
    }


def main():
    parser = argparse.ArgumentParser(description="Train PlantVillage Baseline CNN & MobileNetV2")
    parser.add_argument("--max-per-class", type=int, default=160, help="0 for full dataset")
    parser.add_argument("--baseline-epochs", type=int, default=5)
    parser.add_argument("--transfer-epochs", type=int, default=4)
    parser.add_argument("--finetune-epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=64)
    args = parser.parse_args()

    set_reproducibility()
    TRAINED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)

    X, y, class_names = load_deduplicated_plantvillage(max_per_class=args.max_per_class)

    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=SEED
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, stratify=y_temp, random_state=SEED
    )
    print(f"Split sizes -> Train: {len(X_train)}, Val: {len(X_val)}, Test: {len(X_test)}")

    train_ds = make_tf_dataset(X_train, y_train, args.batch_size, training=True)
    val_ds = make_tf_dataset(X_val, y_val, args.batch_size, training=False)
    test_ds = make_tf_dataset(X_test, y_test, args.batch_size, training=False)

    early_stop = tf.keras.callbacks.EarlyStopping(
        monitor="val_accuracy", patience=3, restore_best_weights=True
    )

    print("\n--- Training Baseline CNN ---")
    baseline_model = build_baseline_cnn(len(class_names))
    baseline_hist = baseline_model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=args.baseline_epochs,
        callbacks=[early_stop],
        verbose=2,
    )
    baseline_metrics = evaluate_model(baseline_model, test_ds, y_test, class_names)
    print(
        f"Baseline CNN Test Accuracy: {baseline_metrics['accuracy']:.4f}, "
        f"F1 Macro: {baseline_metrics['f1_macro']:.4f}"
    )

    print("\n--- Training MobileNetV2 Transfer Learning ---")
    mobilenet_model, base_model = build_mobilenetv2_model(len(class_names))
    mn_hist1 = mobilenet_model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=args.transfer_epochs,
        callbacks=[early_stop],
        verbose=2,
    )

    base_model.trainable = True
    for layer in base_model.layers[:-30]:
        layer.trainable = False
    mobilenet_model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-4),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    mn_hist2 = mobilenet_model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=args.finetune_epochs,
        callbacks=[early_stop],
        verbose=2,
    )
    mobilenet_metrics = evaluate_model(mobilenet_model, test_ds, y_test, class_names)
    print(
        f"MobileNetV2 Test Accuracy: {mobilenet_metrics['accuracy']:.4f}, "
        f"F1 Macro: {mobilenet_metrics['f1_macro']:.4f}"
    )

    if mobilenet_metrics["accuracy"] >= baseline_metrics["accuracy"]:
        best_model = mobilenet_model
        best_name = "MobileNetV2Transfer"
        best_metrics = mobilenet_metrics
    else:
        best_model = baseline_model
        best_name = "BaselineCNN"
        best_metrics = baseline_metrics

    model_file = TRAINED_MODELS_DIR / "leaf_disease_model.keras"
    best_model.save(model_file)
    baseline_model.save(TRAINED_MODELS_DIR / "leaf_disease_baseline.keras")

    labels_file = TRAINED_MODELS_DIR / "disease_class_labels.json"
    labels_file.write_text(json.dumps(class_names, indent=2), encoding="utf-8")

    summary = {
        "dataset": "PlantVillage (spMohanty/PlantVillage-Dataset raw/color, CC0 1.0)",
        "image_size": IMG_SIZE,
        "num_classes": len(class_names),
        "split_counts": {"train": len(X_train), "val": len(X_val), "test": len(X_test)},
        "selected_model": best_name,
        "model_version": "1.0.0",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "baseline_cnn": {
            "accuracy": baseline_metrics["accuracy"],
            "precision_macro": baseline_metrics["precision_macro"],
            "recall_macro": baseline_metrics["recall_macro"],
            "f1_macro": baseline_metrics["f1_macro"],
            "f1_weighted": baseline_metrics["f1_weighted"],
            "history_val_accuracy": [
                round(float(v), 4) for v in baseline_hist.history.get("val_accuracy", [])
            ],
        },
        "mobilenetv2_transfer": {
            "accuracy": mobilenet_metrics["accuracy"],
            "precision_macro": mobilenet_metrics["precision_macro"],
            "recall_macro": mobilenet_metrics["recall_macro"],
            "f1_macro": mobilenet_metrics["f1_macro"],
            "f1_weighted": mobilenet_metrics["f1_weighted"],
            "history_val_accuracy": [
                round(float(v), 4)
                for v in (
                    mn_hist1.history.get("val_accuracy", [])
                    + mn_hist2.history.get("val_accuracy", [])
                )
            ],
        },
        "best_model_metrics": {
            "accuracy": best_metrics["accuracy"],
            "f1_macro": best_metrics["f1_macro"],
            "f1_weighted": best_metrics["f1_weighted"],
        },
    }

    (EVALUATION_DIR / "disease_evaluation_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    (EVALUATION_DIR / "disease_confusion_matrix.json").write_text(
        json.dumps(
            {
                "class_names": class_names,
                "confusion_matrix": best_metrics["confusion_matrix"],
                "per_class_report": best_metrics["per_class_report"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (TRAINED_MODELS_DIR / "disease_model_metadata.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(f"\nSaved best model ({best_name}) to {model_file}")


if __name__ == "__main__":
    main()
