# Dhara Verify

An explainable MVP for AI-assisted land-document verification. It accepts an RTC, sale deed, mutation record, survey sketch, or ownership certificate; extracts known fields; compares them with a curated trusted dataset; checks a content hash; scores review signals; and produces a PDF report.

## What works now

- Django REST API for trusted originals and uploaded verification jobs
- PDF text extraction, with a PaddleOCR adapter for images when its optional runtime is installed
- Kannada/English label-based extraction fallback behind a model-ready interface
- Field-level trusted-record similarity and duplicate-name signals
- Transparent rule-based fraud signals and weighted decision output
- SHA-256 anchoring through a local ledger adapter
- PDF verification report
- React upload and evidence dashboard
- SQLite for zero-configuration development and PostgreSQL configuration for deployment

The API never presents fallback logic as an AI model. Every result includes `engine`, `backend`, and `limitations` fields. LayoutLMv3 + IndicBERT, Sentence-BERT/FAISS, an autoencoder, YOLOv8, and Hyperledger Fabric are the next integration milestones; their interfaces and result slots are already represented, but no fabricated model result is returned.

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

