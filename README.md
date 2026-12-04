# LexiGuard AI

AI-powered contract review platform. Upload a contract and get its clauses, risks, missing protections, and a plain-English summary. You can then ask evidence-grounded questions, compare versions, search across contracts, and export reports.

> **Disclaimer:** This is a portfolio/demo project, **not legal advice**. Do not upload confidential or real legal documents. Always have qualified legal counsel review a contract before signing it.

![LexiGuard AI dashboard](C:\Users\Lenovo\Downloads\LexiGuard AI (clickable)@2x.png)

<!-- Add a screenshot or short demo GIF at docs/screenshot.png (create the docs/ folder). -->

## Features

- **Multi-format upload:** PDF, DOCX, TXT, Markdown, CSV, PNG, JPG, JPEG, TIFF.
- **Extraction:** native PDF/DOCX/text content and table recognition; OCR for scanned PDFs and images (needs Tesseract).
- **Classification:** NDA, SaaS, Service Agreement, Employment Agreement, and more.
- **Clause detection:** key clauses and key details, each with evidence and a confidence score.
- **Risk analysis:** flags risks (e.g. uncapped liability, unclear payments) and missing protections, with a risk score.
- **Executive summary:** plain-English summary, optionally refined by Gemini 2.5 Flash.
- **Grounded Q&A:** answers come only from detected contract evidence; answers without evidence are rejected, not invented.
- **Version comparison:** payment, liability, termination, IP, privacy, and renewal terms.
- **Search:** find concepts such as GDPR, retention, arbitration, or renewal across uploaded contracts.
- **Exports:** PDF, Excel, JSON, and Markdown reports.
- **Evaluation lab:** repeatable benchmarks on CUAD/LEDGAR-style JSONL records (precision, recall, F1, latency).

## How it works

1. The backend extracts text and tables from the uploaded file (OCR if it is a scan).
2. A deterministic, rule-based engine detects clauses, risks, and missing protections, and attaches the supporting evidence from the document.
3. Q&A, search, and comparison are built on that evidence layer.
4. If a Gemini API key is set, Gemini only refines the executive summary. Clause extraction, risks, citations, and Q&A grounding stay local and repeatable.

## Tech stack

| Part | Technology |
|---|---|
| Web app | Next.js 15, TypeScript, Tailwind CSS, React Hook Form, Zod, Recharts, Framer Motion |
| API | Python, FastAPI, Pydantic, Uvicorn |
| Extraction | PyMuPDF (native PDFs/tables), python-docx (DOCX tables), Tesseract (OCR) |
| Analysis | Evidence-first clause/risk rules, deterministic evaluation |
| Optional AI | Google Gemini 2.5 Flash (summary refinement only) |
| Storage (dev) | Local JSON document repository |

## Project structure

```text
frontend/             Next.js dashboard
backend/              FastAPI API and analysis engine
backend/fixtures/     Sample contracts and benchmark data
backend/tests/        Automated API regression tests
outputs/              Beginner testing tutorial
docker-compose.yml    Local Docker deployment
```

## Quick start

### Requirements

- [Node.js 20+](https://nodejs.org/)
- [Python 3.12+](https://www.python.org/downloads/)
- Git
- Docker Desktop *(optional, for Docker deployment)*
- Tesseract OCR *(optional, only for scanned PDFs and images)*

### 1. Clone the repository

```bash
git clone https://github.com/Bhavya-Jain-dot/LexiGuard_ai.git
cd LexiGuard_ai
```

### 2. Start the API (Terminal 1)

**Windows (PowerShell):**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**macOS / Linux:**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The first three commands are only needed the first time. You should see `Uvicorn running on http://127.0.0.1:8000`.

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process Bypass` once in that terminal, then activate again.

### 3. Start the website (Terminal 2)

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000**. Interactive API docs are at **http://localhost:8000/docs**. Press `Ctrl + C` in a terminal to stop a server.

### Run with Docker (alternative)

With Docker Desktop running, from the project root:

```bash
docker compose up --build
```

Then open http://localhost:3000. The web app runs on port 3000 and the API on port 8000. Analysis data is stored in `backend/data/`.

## Usage

### Analyze a contract

1. Open http://localhost:3000 and click **Analyze contract**.
2. Click **Choose files** and select a supported file.
3. Confirm the filename appears in the green selected-file message, then click **Start review**.

For a first test, use `backend/fixtures/manual-tests/01-balanced-nda.txt`. The review page shows the risk score, executive summary, key information, clauses, risks, missing-clause checks, and a question box.

### Ask questions

On a completed review, use **Ask this contract**. Try:

- `Can either party terminate this agreement?`
- `What are the payment obligations?`
- `Who owns the intellectual property?`
- `Is arbitration required?`

### Export a report

Click **Export report** on a review page and choose PDF, Excel, JSON, or Markdown.

### Compare two versions

1. Analyze both documents first.
2. Open **Compare versions** and select the baseline and the revised document.
3. Click **Compare**.

Try `03-saas-version-1.txt` and `04-saas-version-2.txt` from `backend/fixtures/manual-tests/`. The comparison should flag changes to payment, liability, termination, IP, data privacy, and renewal.

### Search across contracts

Analyze `05-data-privacy-search.txt`, open **Semantic search**, and search for `GDPR`, `data retention`, `arbitration`, or `automatic renewal`. Click a result to open its evidence source.

### Dashboard

Shows contract counts, average risk score, processing time, clause coverage, categories, and recent reviews. Upload several fixtures first so the charts have data.

### Evaluation lab

Open **Evaluation**, click **Load sample**, then **Run benchmark** to see clause precision, recall, F1, risk accuracy, missing-clause accuracy, latency, and throughput.

### Recognized tables

Upload `06-contract-pricing-table.csv` and open the **Tables** tab on the review. DOCX tables and compatible native-PDF tables are also extracted.

### Sample test documents

| File | What it tests |
|---|---|
| `01-balanced-nda.txt` | Low-risk NDA, clauses, Q&A, exports |
| `02-high-risk-services.txt` | Unlimited liability, missing termination, vague payment risk |
| `03-saas-version-1.txt` | Original contract for comparison |
| `04-saas-version-2.txt` | Revised contract with material legal changes |
| `05-data-privacy-search.txt` | GDPR and data-retention search |
| `06-contract-pricing-table.csv` | Table recognition and display |

The full click-by-click guide is in `outputs/LexiGuard-AI-Full-Testing-Tutorial.md`.

## Testing

With the API environment active:

```bash
cd backend
pytest -q
```

The regression tests cover upload, analysis, clause extraction, risks, grounded Q&A, all export formats, search, comparison, dashboard metrics, and the evaluation endpoint.

Command-line benchmark:

```bash
cd backend
python -m app.evaluation.runner --dataset fixtures/sample_evaluation.jsonl
```

Each JSONL record can contain:

```json
{
  "text": "Contract text goes here",
  "expected_clauses": ["Confidentiality", "Termination"],
  "expected_risks": ["Potential unlimited liability"],
  "expected_missing_clauses": ["Data Privacy"]
}
```

## Optional setup

### Gemini summary refinement

Gemini is optional. Without it, all core features still work.

1. Copy `backend/.env.example` to `backend/.env`.
2. Set `GEMINI_API_KEY=your_google_ai_studio_key_here`.
3. Restart the API.

> **Never commit `backend/.env`.** It is already listed in `.gitignore`.

### OCR for scanned documents

1. Install [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) (Windows build) and make sure it is on your `PATH`.
2. Open a new terminal and verify with `tesseract --version`.
3. Restart the API and upload a scanned PDF or image.

The review page shows `OCR confidence`. If Tesseract is missing, the app shows a setup message instead of making up a result.

## Deploy online (Vercel + Render demo)

This gives you a public demo URL. It is **not** suitable for real legal data, because the API uses local JSON storage.

**1. API on Render**

1. In [Render](https://render.com/), click **New +** → **Web Service** and connect this repository.
2. Use these settings:

| Setting | Value |
|---|---|
| Root directory | `backend` |
| Runtime | Python 3 |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |

3. Add the environment variable `CORS_ORIGINS` (temporarily `http://localhost:3000`).
4. Deploy, then check `https://YOUR-API-URL/health` returns `"status":"ok"`.
5. Optional: add `GEMINI_API_KEY` in Render's environment variables (never in the repository).

**2. Website on Vercel**

1. In [Vercel](https://vercel.com/), click **Add New** → **Project** and import this repository.
2. Set **Root Directory** to `frontend`.
3. Add the environment variable `NEXT_PUBLIC_API_BASE_URL` = `https://YOUR-API-URL/api/v1`.
4. Deploy and copy your Vercel URL.

**3. Connect them**

Set `CORS_ORIGINS` on Render to your exact Vercel URL (for example `https://lexiguard-ai.vercel.app`), redeploy, then upload a small TXT contract to confirm it works.

> **Limitation:** Render's free services may sleep and have no durable file storage, so the JSON database can reset after a restart or redeploy.

## Troubleshooting

| Problem | Fix |
|---|---|
| Website says the API is unreachable | Start the API in `backend` and check http://localhost:8000/health |
| A text file does not appear after choosing it | Use **Choose files**, select a `.txt` file, verify the green filename message, then click **Start review** |
| PowerShell will not activate `.venv` | Run `Set-ExecutionPolicy -Scope Process Bypass` in that terminal |
| Port 3000 or 8000 is already in use | Stop the earlier server with `Ctrl + C`, or use another port and update the API URL |
| Scanned/image-only PDF fails | Install Tesseract, open a new terminal, verify with `tesseract --version`, restart the API |
| Old comparison does not reflect new rules | Restart the API and re-upload both files; stored analyses keep the result from upload time |
| Vercel works but uploads fail | Make sure `NEXT_PUBLIC_API_BASE_URL` ends in `/api/v1` and Render's `CORS_ORIGINS` exactly matches the Vercel URL |

## Current scope and limitations

- Single workspace, with no authentication or roles.
- Local JSON storage instead of MongoDB, Qdrant, Redis/Celery.
- Analysis is rule-based so results are repeatable; Gemini only enhances summaries.
- Scanned documents need Tesseract installed (it is not bundled).
- A production deployment would additionally need a database, object storage, authentication, encryption, audit controls, and legal/compliance review.

## License

Released under the [MIT License](LICENSE).
