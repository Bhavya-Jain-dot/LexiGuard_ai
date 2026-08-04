# LexiGuard AI

LexiGuard AI is a legal-document intelligence platform for reviewing contracts. Upload a contract to detect clauses, identify risks and missing protections, generate a plain-English summary, ask grounded questions, compare contract versions, search a document library, and export reports.

> **Important:** This is a portfolio/demo application, not legal advice. Always have qualified legal counsel review a contract before signing it.

## What it does

- Upload **PDF, DOCX, TXT, Markdown, CSV, PNG, JPG, JPEG, or TIFF** contracts.
- Extract native PDF/DOCX/text content, recognize document tables, and OCR scanned PDFs/images when Tesseract is installed.
- Classify contracts (NDA, SaaS, Service Agreement, Employment Agreement, and more).
- Detect key clauses, extract key details, and assign evidence/confidence.
- Identify missing protections and risks such as uncapped liability or unclear payments.
- Generate an executive summary; optionally refine it with Gemini 2.5 Flash.
- Ask questions using detected contract evidence only.
- Compare two contract versions across payment, liability, termination, IP, privacy, and renewal terms.
- Search uploaded contracts for legal concepts such as GDPR, retention, arbitration, or renewal.
- Export PDF, Excel, JSON, and Markdown reports.
- Run repeatable evaluation benchmarks using CUAD/LEDGAR-style JSONL records.

## Technology

| Part | Technology |
|---|---|
| Web app | Next.js 15, TypeScript, Tailwind CSS, React Hook Form, Zod, Recharts, Framer Motion |
| API | Python, FastAPI, Pydantic, Uvicorn |
| Extraction | PyMuPDF for native PDFs/tables; python-docx for DOCX tables; Tesseract for scanned-document OCR |
| Local analysis | Evidence-first clause/risk rules and deterministic evaluation |
| Optional AI | Google Gemini 2.5 Flash API for executive-summary refinement |
| Development storage | Local JSON document repository |

## Project structure

```text
frontend/                  Next.js dashboard
backend/                   FastAPI API and analysis engine
backend/fixtures/          Sample contracts and benchmark data
backend/tests/             Automated API regression tests
outputs/                   Beginner testing tutorial
docker-compose.yml         Local Docker deployment
```

## Requirements

Install these first:

- [Node.js 20+](https://nodejs.org/)
- [Python 3.12+](https://www.python.org/downloads/)
- Git (only needed to publish to GitHub)
- Docker Desktop (optional; only needed for Docker deployment)
- Tesseract OCR (optional; needed only for scanned PDFs or image uploads)

Check the installed versions:

```powershell
node --version
python --version
git --version
```

## Run locally on Windows

Open this project folder in File Explorer, then choose **Open in Terminal**. Open two PowerShell tabs.

### Terminal 1: start the API

```powershell
cd "C:\Users\Bhavya Jain\Documents\Codex\2026-08-04\yo\backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Only the first three commands are needed the first time. Leave this terminal running. You should see `Uvicorn running on http://127.0.0.1:8000`.

If PowerShell blocks activation, run this once in that terminal, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
```

### Terminal 2: start the website

```powershell
cd "C:\Users\Bhavya Jain\Documents\Codex\2026-08-04\yo\frontend"
npm install
npm run dev
```

Open **http://localhost:3000** in your browser. The interactive API documentation is available at **http://localhost:8000/docs**.

To stop either server, click its terminal and press `Ctrl + C`.

## How to use every feature

### 1. Analyze a contract

1. Open http://localhost:3000.
2. Click **Analyze contract**.
3. Click **Choose files**.
4. Select a PDF, DOCX, TXT, Markdown, CSV, PNG, JPG, JPEG, or TIFF file.
5. Confirm that the filename appears in the green selected-file message.
6. Click **Start review**.

For a first test, use:

```text
backend/fixtures/manual-tests/01-balanced-nda.txt
```

The review page shows the risk score, executive summary, key information, clauses, risks, missing-clause checks, and a question box.

### 2. Ask questions about a contract

Open a completed review and use **Ask this contract**. Try:

- `Can either party terminate this agreement?`
- `What are the payment obligations?`
- `Who owns the intellectual property?`
- `Is arbitration required?`

The app answers only from uploaded contract evidence. A response without evidence is intentionally rejected instead of invented.

### 3. Export a report

On a review page, click **Export report** and choose PDF, Excel, JSON, or Markdown. Your browser downloads the file automatically.

### 4. Compare two contract versions

1. Analyze both documents first.
2. Open **Compare versions** in the left menu.
3. Select the original document as **Original / baseline**.
4. Select the revised document as **Revised version**.
5. Click **Compare**.

Use these two fixtures:

```text
backend/fixtures/manual-tests/03-saas-version-1.txt
backend/fixtures/manual-tests/04-saas-version-2.txt
```

The comparison should flag changes to payment terms, liability caps, termination, intellectual property, data privacy, and renewal. The selector displays upload time, so you can distinguish a newly re-uploaded file from an older copy.

### 5. Search across contracts

1. Analyze `backend/fixtures/manual-tests/05-data-privacy-search.txt`.
2. Open **Semantic search**.
3. Search for `GDPR`, `data retention`, `arbitration`, or `automatic renewal`.
4. Click a result to open its evidence source.

Search includes detected clauses and useful document passages, so concepts that occur inside a schedule can be found even without a matching clause title.

### 6. Dashboard

Open **Dashboard** to see uploaded contract counts, average risk score, processing time, clause coverage, contract categories, and recent reviews. Upload several fixtures first so the charts have data.

### 7. Evaluation lab

Open **Evaluation**, click **Load sample**, and then **Run benchmark**. The metrics report clause precision, recall, F1, risk accuracy, missing-clause accuracy, latency, and throughput.

### 8. View recognized tables

Upload `backend/fixtures/manual-tests/06-contract-pricing-table.csv`, then open the completed review. The **Tables** tab displays recognized rows and columns. DOCX tables and compatible native-PDF tables are also extracted and shown in this tab.

## Full test material

These ready-made test documents are included:

| File | What it tests |
|---|---|
| `01-balanced-nda.txt` | Low-risk NDA, clauses, Q&A, exports |
| `02-high-risk-services.txt` | Unlimited liability, missing termination, vague payment risk |
| `03-saas-version-1.txt` | Original contract for comparison |
| `04-saas-version-2.txt` | Revised contract with material legal changes |
| `05-data-privacy-search.txt` | GDPR and data-retention search |
| `06-contract-pricing-table.csv` | Table recognition and table display |

Read the complete click-by-click testing guide here:

```text
outputs/LexiGuard-AI-Full-Testing-Tutorial.md
```

## Automated tests

With the API environment active, run:

```powershell
cd backend
pytest -q
```

The regression tests cover upload, analysis, clause extraction, risks, grounded Q&A, all export formats, search, comparison, dashboard metrics, and the evaluation endpoint.

For a command-line benchmark:

```powershell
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

## Optional Gemini setup

Gemini is optional. Without it, the local analysis engine still performs all core functions.

1. Copy `backend/.env.example` to `backend/.env`.
2. Open `backend/.env`.
3. Set your key:

```env
GEMINI_API_KEY=your_google_ai_studio_key_here
```

4. Restart the API.

When configured, Gemini 2.5 Flash refines the executive summary with a strict JSON prompt. Clause extraction, risks, citations, and question grounding remain evidence-based local functions.

**Never commit `backend/.env` to GitHub.** It is already ignored by `.gitignore`.

## Optional scanned-document OCR setup

OCR is available for PNG, JPG, JPEG, TIFF, and image-only/scanned PDFs through the local Tesseract engine.

1. Install [Tesseract OCR for Windows](https://github.com/UB-Mannheim/tesseract/wiki).
2. During installation, ensure Tesseract is added to your system `PATH` (or restart Windows after installation).
3. Open a new PowerShell window and verify:

```powershell
tesseract --version
```

4. Restart the LexiGuard API and upload a scanned image or scanned PDF.

The review page displays `OCR confidence` and an OCR completion message. If Tesseract is not installed, the app gives a clear setup message instead of producing a made-up result.

## Deploy locally with Docker

This is the simplest deployment method when Docker Desktop is installed.

1. Open Docker Desktop and wait until it says it is running.
2. Open PowerShell in the project root.
3. Run:

```powershell
docker compose up --build
```

4. Open http://localhost:3000.

Docker starts the web app on port 3000 and the API on port 8000. Local analysis data is stored in `backend/data/` on your computer. Stop the deployment with `Ctrl + C`.

## Deploy online: Vercel + Render portfolio demo

This makes the project accessible from a public URL. It is suitable for a demonstration or portfolio—not a production legal-data system—because the current API uses local JSON storage.

### Step 1: publish the code to GitHub

Create an empty GitHub repository, then run from the project root:

```powershell
git init
git add .
git commit -m "Initial LexiGuard AI platform"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/lexiguard-ai.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username. Do not upload API keys.

### Step 2: deploy the API on Render

1. Sign in to [Render](https://render.com/) and click **New +** → **Web Service**.
2. Connect your GitHub repository.
3. Use these settings:

| Setting | Value |
|---|---|
| Root directory | `backend` |
| Runtime | Python 3 |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |

4. Add an environment variable named `CORS_ORIGINS`. Set it temporarily to `http://localhost:3000`.
5. Click **Create Web Service** and wait for deployment.
6. Copy the deployed API URL, for example `https://lexiguard-api.onrender.com`.
7. Visit `https://YOUR-API-URL/health`; you should receive a JSON response with `"status":"ok"`.

Optional: add `GEMINI_API_KEY` in Render’s environment variables. Never put that key in the GitHub repository.

### Step 3: deploy the website on Vercel

1. Sign in to [Vercel](https://vercel.com/) and click **Add New** → **Project**.
2. Import the same GitHub repository.
3. Set **Root Directory** to `frontend`.
4. Before deploying, open **Environment Variables** and add:

| Name | Value |
|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `https://YOUR-API-URL/api/v1` |

5. Click **Deploy**.
6. Copy the deployed Vercel URL, for example `https://lexiguard-ai.vercel.app`.

### Step 4: connect Vercel to Render

1. Return to your Render API service.
2. Change `CORS_ORIGINS` to your exact Vercel URL, for example:

```text
https://lexiguard-ai.vercel.app
```

3. Save the environment change and redeploy the Render service.
4. Open your Vercel URL and upload a small TXT contract to confirm the connection.

### Important online-deployment limitation

Render’s free/demo services may sleep and do not provide durable local file storage. The local JSON database can reset after restarts or redeploys. Do not upload confidential or real legal documents to this demo deployment.

For a real multi-user deployment, implement and configure the prepared integration boundaries with MongoDB, object storage, authentication, Qdrant, Redis/Celery, OCR workers, encryption, audit controls, and legal/compliance review.

## Troubleshooting

| Problem | Fix |
|---|---|
| Website says API is unreachable | Start the API in `backend` and check http://localhost:8000/health |
| A text file does not appear after choosing it | Use **Choose files**, select a `.txt` file, verify the green filename message, then click **Start review** |
| PowerShell will not activate `.venv` | Run `Set-ExecutionPolicy -Scope Process Bypass` in that terminal |
| Port 3000 or 8000 is already used | Stop the earlier server with `Ctrl + C`, or choose another port and update the API URL |
| Scanned/image-only PDF fails | Install Tesseract OCR, open a new terminal, verify with `tesseract --version`, then restart the API |
| Old comparison result does not reflect new rules | Restart the API and re-upload both files; stored analyses preserve the result created at upload time |
| Vercel works but uploads fail | Confirm `NEXT_PUBLIC_API_BASE_URL` includes `/api/v1`, and Render `CORS_ORIGINS` exactly matches the Vercel URL |

## Current scope and intentional simplifications

- Native PDF/DOCX/text extraction and table recognition are included.
- Image-only/scanned PDFs and images are supported when the free local Tesseract OCR engine is installed; that engine is not bundled in this repository.
- The demo uses a single workspace rather than real authentication and roles.
- The demo uses local JSON storage rather than MongoDB/Qdrant/Redis/Celery.
- The local rules are repeatable for testing; Gemini is optional and only enhances summaries.

These are known scope choices, not hidden failures.
