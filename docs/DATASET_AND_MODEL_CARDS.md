# Dataset & Model Documentation — AgriSense AI

## 1. Leaf Disease Detection (Module 1)
- **Dataset:** PlantVillage (`spMohanty/PlantVillage-Dataset`, `raw/color` directory)
- **License:** CC0 1.0 Universal (Public Domain Dedication)
- **Classes:** 38 classes across 14 crop species (Apple, Blueberry, Cherry, Corn/Maize, Grape, Orange, Peach, Bell Pepper, Potato, Raspberry, Soybean, Squash, Strawberry, Tomato).
- **Stratified Sampling & Leakage Prevention:** Images are deduplicated by MD5 byte hash and split deterministically (70% train / 15% validation / 15% test, stratified by class).
- **Models Compared:**
  1. **Baseline CNN:** 4-block Conv2D + BatchNorm + MaxPooling + GlobalAveragePooling + Dropout.
  2. **MobileNetV2 Transfer Learning:** ImageNet-pretrained `MobileNetV2` backbone (frozen base training followed by top-30 layer fine-tuning at `lr=1e-4`), with random flip, rotation, zoom, and contrast augmentation.
- **Safety & Interpretability:**
  - OpenCV image quality gate (minimum dimensions, Laplacian blur check, brightness/contrast bounds, vegetation hue check).
  - Confidence & class-margin uncertainty gate (`< 0.60` confidence or `< 0.15` top-2 margin returns **Inconclusive**).
  - Grad-CAM heatmap overlay saved for visual inspection.
  - Non-prescriptive educational guidance only.

## 2. NLP Soil Report Analyzer (Module 2)
- **Reference Standards:** ICAR / Indian Soil Health Card (SHC) critical limits for pH, Electrical Conductivity (`dS/m`), Organic Carbon (`%`), Available N, P, K (`kg/ha`), and micronutrients S, Zn, Fe, B (`ppm`).
- **Pipeline:** PyMuPDF digital text extraction → automatic 220 DPI rasterization + OpenCV preprocessing + Tesseract OCR fallback for scanned PDFs/images → spaCy + boundary-checked regex parameter extraction → unit normalization → ICAR classification.
- **Safety:** Unavailable parameters remain `null` (`missing`) and are never fabricated. Low-confidence OCR or extreme values are flagged (`needs_manual_review = true`) for farmer verification.

## 3. Crop Yield Prediction Engine (Module 3)
- **Dataset:** Historical Indian Agricultural Crop Yield Dataset (`crop_yield.csv`, 1997–2020 across Indian states, derived from DES / data.gov.in agricultural statistics; 19,689 raw records).
- **Preprocessing & Leakage Prevention:**
  - Strips whitespace in `Crop`, `Season`, `State`.
  - Excludes `Coconut` (172 rows) because Indian agricultural statistics report coconut yield in nuts/ha rather than metric tonnes/ha.
  - Excludes extreme >99.8th percentile transcription outliers and invalid `Area <= 0`.
  - **Chronological Split:** Training on `Crop_Year <= 2015` (15,234 rows) and evaluation on `Crop_Year > 2015` (4,243 rows).
  - Excludes state-year aggregate `Fertilizer`/`Pesticide`/`Production` columns to prevent target/scale leakage and keep only farmer-knowable features (`Crop`, `Season`, `State`, `Area`, `Annual_Rainfall`).
- **Models Compared (`scikit-learn`):**
  - `LinearRegression` (MAE `2.3606`, RMSE `5.6960`, R² `0.7219`)
  - `RandomForestRegressor` (MAE `1.2850`, RMSE `3.4436`, R² `0.8984`)
  - `GradientBoostingRegressor` (MAE `1.2867`, RMSE `3.4064`, R² `0.9005`) — **Selected Best Model**
- **Calibration:** Empirical 80th-percentile absolute residual from the held-out test set provides a calibrated uncertainty interval (`predicted ± residual_p80`).
