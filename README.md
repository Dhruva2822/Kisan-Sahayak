# AgriSense AI – Intelligent Smart Farming Automation & Trend Analysis

AgriSense AI is an end-to-end, mobile-first agricultural decision-support web application built with **React + Vite + TypeScript + Tailwind CSS**, **FastAPI + SQLAlchemy (SQLite / PostgreSQL)**, **TensorFlow/Keras**, **PyMuPDF + Tesseract OCR + spaCy**, and **scikit-learn**.

---

## 1. Problem Statement & Objectives
Farmers often lack accessible tools that unify crop leaf health screening, Soil Health Card interpretation, historical yield forecasting, and live weather advisories in local languages. AgriSense AI provides:
- **Leaf Disease Detection (CNN & MobileNetV2 + Grad-CAM)** with image quality checks and an uncertainty gate (returns *Inconclusive* instead of guessing).
- **NLP Soil Report Analyzer** supporting digital PDFs, scanned PDFs/images (PyMuPDF + Tesseract OCR), raw text, and manual entry, mapped to ICAR Soil Health Card critical limits with interactive farmer review.
- **Crop Yield Prediction Engine** trained with chronological splits on historical Indian agricultural datasets (`LinearRegression`, `RandomForestRegressor`, `GradientBoostingRegressor`) saved via Joblib.
- **Interactive Farm Dashboard & Analytics** with filtering, Recharts visualizations, CSV export, and printable reports.
- **Live Weather (Open-Meteo) & Rule-Based Smart Recommendations** explaining the exact data condition behind every alert.
- **Farmer-First Bilingual PWA** supporting **English** and **Telugu (తెలుగు)**, mobile camera capture, installable PWA mode, and offline viewing of cached records.

---

## 2. Technology Stack
- **Frontend:** React 18, Vite, TypeScript, Tailwind CSS, Lucide React, Recharts, Axios, `vite-plugin-pwa`, Vitest
- **Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0, Argon2 password hashing (`passlib`), JWT (`python-jose`), `slowapi` rate limiting
- **AI / ML / NLP:** TensorFlow / Keras, scikit-learn, Pandas, NumPy, Joblib, OpenCV, Pillow, PyMuPDF, Tesseract OCR (`pytesseract`), spaCy (`en_core_web_sm`)
- **Database:** SQLite (default development) & PostgreSQL-compatible via `DATABASE_URL`

---

## 3. System Architecture
```text
Farmer Web/Mobile PWA (React + TypeScript + Offline Cache)
        │  REST/JSON + JWT + Multipart Uploads
        ▼
FastAPI Backend (/api/auth, /api/farms, /api/disease, /api/soil, /api/yield, /api/dashboard, /api/weather, /api/recommendations, /api/history, /api/reports)
        │
        ├──► Leaf Disease Predictor (MobileNetV2 / Baseline CNN + OpenCV Quality Gate + Grad-CAM)
        ├──► Soil NLP & OCR Engine (PyMuPDF + Tesseract OCR + spaCy + ICAR Reference Limits)
        ├──► Crop Yield Engine (Joblib scikit-learn Pipeline + Residual Uncertainty Interval)
        ├──► Open-Meteo Weather Client + Transparent Rule-Based Advisory Engine
        ▼
Relational Database (SQLite / PostgreSQL)
```

---

## 4. Datasets & Model Training Methodology
See [docs/DATASET_AND_MODEL_CARDS.md](docs/DATASET_AND_MODEL_CARDS.md) for full details.

### Datasets Used
1. **PlantVillage (`spMohanty/PlantVillage-Dataset`, `raw/color`):**
   - License: CC0 1.0 Public Domain.
   - 38 leaf classes across 14 crop species.
   - Setup: `python datasets/download_plantvillage_subset.py --per-class 200` (or full `raw/color` clone).
   - Leakage prevention: MD5 deduplication + stratified 70% train / 15% validation / 15% test split.
2. **Historical Indian Agricultural Crop Yield Dataset (`crop_yield.csv`):**
   - Derived from DES / data.gov.in Indian state-level crop statistics (1997–2020, 19,689 raw rows).
   - Chronological split (`Crop_Year <= 2015` train: 15,234 rows; `Crop_Year > 2015` test: 4,243 rows).
   - `Coconut` excluded due to unit mismatch (nuts/ha vs tonnes/ha); state-year aggregate fertilizer/pesticide columns excluded to prevent leakage.
3. **ICAR Soil Health Card Reference Limits:**
   - Verified agronomic thresholds for pH, EC, Organic Carbon, N, P, K, S, Zn, Fe, and B.

### Evaluation Results
*(Actual metrics saved under `ml/evaluation/` after running training scripts)*

- **Yield Prediction (`ml/evaluation/yield_evaluation_summary.json`):**
  - `LinearRegression`: MAE `2.3606`, RMSE `5.6960`, R² `0.7219`
  - `RandomForestRegressor`: MAE `1.2850`, RMSE `3.4436`, R² `0.8984`
  - `GradientBoostingRegressor` (**Selected**): MAE `1.2867`, RMSE `3.4064`, R² `0.9005`
- **Leaf Disease Detection (`ml/evaluation/disease_evaluation_summary.json`):**
  - Dataset split: 6,072 unique images across 38 classes (4,250 train / 911 val / 911 test).
  - `BaselineCNN` (5 epochs from scratch on CPU): Test Accuracy `0.0274`, Macro Precision `0.0011`, Macro Recall `0.0274`, Macro F1 `0.0021`.
  - `MobileNetV2Transfer` (**Selected**, 4 frozen + 3 fine-tuned epochs): Test Accuracy `0.9265` (92.65%), Macro Precision `0.9282`, Macro Recall `0.9265`, Macro F1 `0.9261`.

---

## 5. Local Setup & Execution (Without Docker)

### Prerequisites
- Python `3.12+`
- Node.js `20+` & npm
- Tesseract OCR installed locally (optional if only uploading digital PDFs or text/manual soil reports; required for scanned image/PDF OCR)

### 1. Environment Configuration
```bash
cp .env.example .env
```
Edit `.env` and set a strong `SECRET_KEY`. To use PostgreSQL in production, set:
```env
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/agrisense
```

### 2. Backend Setup & Model Training
```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r backend\requirements.txt
.\.venv\Scripts\python -m spacy download en_core_web_sm

# Train Yield Prediction model (writes ml/trained_models/yield_model.joblib)
.\.venv\Scripts\python ml\yield_prediction\train_yield_model.py

# Download PlantVillage balanced subset & train Leaf Disease models
.\.venv\Scripts\python datasets\download_plantvillage_subset.py --per-class 200
.\.venv\Scripts\python ml\disease_detection\train_disease_models.py

# Start FastAPI server (Swagger UI at http://127.0.0.1:8000/docs)
cd backend
..\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173** in your browser.

---

## 6. Running Tests
```powershell
# Backend Pytest suite
.\.venv\Scripts\python -m pytest backend\tests -v

# Frontend TypeScript check, production build & Vitest
cd frontend
npm run build
npm test
```

---

## 7. API Endpoints (Swagger UI: `/docs`)
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `PUT /api/auth/profile`
- `GET /api/farms`, `POST /api/farms`, `PUT /api/farms/{id}`, `DELETE /api/farms/{id}`, `GET/POST /api/farms/{id}/crops`
- `POST /api/disease/predict`, `GET /api/disease/status`
- `POST /api/soil/analyze`, `POST /api/soil/analyze-json`, `PUT /api/soil/{id}/verify`
- `POST /api/yield/predict`, `POST /api/yield/actual`, `GET /api/yield/metadata`
- `GET /api/dashboard`
- `GET /api/weather`, `GET /api/recommendations`, `POST /api/recommendations/{id}/dismiss`
- `GET /api/history`, `DELETE /api/history/{type}/{id}`, `GET /api/reports/export`

---

## 8. Deployment Guide (Without & With Docker)
- **Docker:** Run `docker compose up --build` (mounts `ml/trained_models` and `backend/uploads`).
- **Separate Cloud Hosting:**
  - **Frontend:** Deploy `frontend/dist` (`npm run build`) to Vercel, Netlify, or Cloudflare Pages with `VITE_API_BASE_URL=https://your-api-domain.com/api`.
  - **Backend:** Deploy `backend/` + `ml/` to Render, Railway, or a Linux VM running `uvicorn app.main:app --host 0.0.0.0 --port 8000`, backed by managed PostgreSQL (`DATABASE_URL`) and restricted `CORS_ORIGINS`.

---

## 9. Known Limitations & Future Enhancements
- **CPU Inference & Dataset Scope:** PlantVillage consists of controlled background leaf photos for 38 classes across 14 crops; field images with complex backgrounds or unlisted crops may trigger the *Inconclusive* safety gate.
- **State-Level Yield Granularity:** Historical yield training data is aggregated at state level; adding district-level soil & irrigation telemetry would refine local forecasts.
- **Advisory Scope:** Recommendations are transparent rule-based decision aids and not substitutes for certified agronomist or KVK field diagnoses.
