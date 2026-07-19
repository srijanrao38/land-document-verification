# Dhara Verify

An explainable MVP for AI-assisted land-document verification. It accepts an RTC, sale deed, mutation record, survey sketch, or ownership certificate; extracts known fields; compares them with a curated trusted dataset; checks a content hash; scores review signals; and produces a PDF report.

## Project status

This repository is ready to present as a major-project MVP. The completed scope is an end-to-end Django REST + React system with document upload, trusted-record ingestion, explainable verification scoring, local hash anchoring, duplicate/risk signals, and PDF report generation.

The advanced AI and production blockchain interfaces are intentionally model-ready adapters unless the required trained weights, datasets, and Fabric gateway configuration are supplied. The app exposes those limitations in API responses and the UI instead of presenting fallback logic as a real trained model.

## What works now

- Django REST API for trusted originals and uploaded verification jobs
- PDF text extraction, with a PaddleOCR adapter for images when its optional runtime is installed
- Kannada/English label-based extraction fallback behind a model-ready interface
- Deterministic trusted-knowledge-base training artifact via `python manage.py train_knowledge_base`
- Field-level trusted-record similarity and duplicate-name signals
- Transparent rule-based fraud signals and weighted decision output
- SHA-256 anchoring through the Django ledger table and append-only local chain ledger
- PDF verification report
- React upload and evidence dashboard
- SQLite for zero-configuration development and PostgreSQL configuration for deployment

The API never presents fallback logic as an AI model. Every result includes `engine`, `backend`, and `limitations` fields. LayoutLMv3 + IndicBERT, Sentence-BERT/FAISS, an autoencoder, YOLOv8, and Hyperledger Fabric are the next integration milestones; their interfaces and result slots are already represented, but no fabricated model result is returned.

## Prompt compliance map

| Prompt module | Current implementation |
|---|---|
| PaddleOCR OCR | Image/scanned-PDF adapter runs when PaddleOCR is installed; PDF text extraction works by default. |
| OpenCV preprocessing | Capability check is exposed; heavy preprocessing is left to the OCR/YOLO runtimes when installed. |
| LayoutLMv3 + IndicBERT | Model-ready extraction interface with explicit fallback when model paths are not configured. |
| Trusted knowledge base training | Trusted documents are stored in the database and can be indexed with `train_knowledge_base`. |
| Sentence-BERT + FAISS | Uses local model files when configured; otherwise falls back to deterministic normalized similarity without network calls. |
| Autoencoder fraud detection | Uses PyTorch autoencoder when available, with deterministic reconstruction fallback and explainable rule signals. |
| YOLOv8 boundary detection | Survey-sketch adapter runs when Ultralytics and weights are configured; otherwise returns a safe `not_run` status. |
| Hyperledger Fabric | HTTP gateway adapter is implemented for `FABRIC_GATEWAY_URL`; local chain ledger is used for development. |
| SHA-256 | Trusted and uploaded documents are hashed. Trusted originals are anchored; uploaded hashes are verified against the ledger. |
| Django REST + React | Implemented end-to-end with upload, results, capabilities, retry, and PDF report endpoints. |
| PostgreSQL | Supported through environment variables; SQLite remains the zero-config local default. |

## Run locally

Backend (PowerShell):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py createsuperuser
.\.venv\Scripts\python manage.py runserver
```

Frontend, in another terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173`. The API is at `http://localhost:8000/api/` and Django admin is at `http://localhost:8000/admin/`.

## Seed the trusted knowledge base

Use Django admin, or send multipart form data to `POST /api/trusted-documents/` with:

- `document_type`
- `source_file`
- `owner_name`, `survey_number`, `village`, `land_area`
- optional `taluk`, `district`, `mutation_number`, `registration_number`

Only trusted-document ingestion anchors a hash. Citizen uploads are looked up against the ledger and are never silently enrolled as trusted originals.

Build the local knowledge-base artifact after adding trusted records:

```powershell
cd backend
python manage.py train_knowledge_base
```

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health/` | Health check |
| GET/POST | `/api/trusted-documents/` | List or ingest trusted originals |
| GET/POST | `/api/verifications/` | List or submit verification jobs |
| GET | `/api/verifications/{id}/` | Verification result |
| GET | `/api/verifications/{id}/report/` | PDF report |

Uploads may include an `input_fields` JSON object for assisted local testing when OCR/model weights are not available. This is clearly identified as `user_assisted` in the result.

## Test

```powershell
cd backend
python manage.py test
python manage.py check
```

```powershell
cd frontend
npm.cmd run build
```

## Production work remaining

1. Move pipeline execution to Celery/Redis workers and add progress events.
2. Train/evaluate LayoutLMv3 + IndicBERT using versioned, consented annotations; keep a holdout set and per-language metrics.
3. Replace local similarity with Sentence-BERT embeddings and a versioned FAISS index.
4. Train the anomaly model only after defining time-aware splits and human-reviewed fraud labels/signals.
5. Build the survey-sketch annotation set, YOLO inference worker, and geometric comparison logic.
6. Replace `LocalLedger` with a Fabric gateway; store sensitive owner data off-chain or as a keyed digest rather than plaintext.
7. Add authentication, roles, audit logs, malware scanning, encryption, retention rules, and signed reports.

This tool is decision support. A high score is not proof of title, and a low score is not proof of fraud.
