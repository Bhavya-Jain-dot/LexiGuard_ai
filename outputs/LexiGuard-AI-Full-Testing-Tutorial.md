# LexiGuard AI: Full Testing Tutorial and Test Material

This guide lets you test every implemented screen and API workflow as a beginner. The test files are in `backend/fixtures/manual-tests/`.

## 1. Start the application

Open **two PowerShell terminals**.

Terminal 1 — API:

```powershell
cd "C:\Users\Bhavya Jain\Documents\Codex\2026-08-04\yo\backend"
python -m venv .venv             # only needed the first time
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt  # only needed the first time
uvicorn app.main:app --reload --port 8000
```

Terminal 2 — website:

```powershell
cd "C:\Users\Bhavya Jain\Documents\Codex\2026-08-04\yo\frontend"
npm install                      # only needed the first time
npm run dev
```

Open http://localhost:3000. Keep both terminals open. If a PowerShell activation-policy warning appears, run `Set-ExecutionPolicy -Scope Process Bypass`, then activate the environment again.

## 2. Upload procedure (use this every time)

1. Click **Analyze contract**.
2. Click **Choose files**. Do not type a path manually.
3. Browse to `backend/fixtures/manual-tests/`.
4. Select a `.txt` file. Its filename must appear in a green selected-file message.
5. Click **Start review**.
6. Wait for the contract review page. If you see an API error, confirm terminal 1 is running and visit http://localhost:8000/health.

## 3. Manual test checklist

### A. Balanced NDA — low-risk review

Upload `01-balanced-nda.txt`.

Expected result:

- Category: **NDA**.
- Risk score: **0/100** or very low.
- Clauses include Confidentiality, Termination, Governing Law, Dispute Resolution, and Arbitration.
- Executive summary explains that the document is an NDA.

On the review page:

1. Open the **Clauses** tab and read the extracted evidence.
2. Open **Risks**. It should not show a material missing-clause warning.
3. In **Ask this contract**, ask: `Can either party terminate this agreement?`
4. Confirm that the answer is grounded and contains at least one citation.
5. Use **Export report** to download PDF, Excel, JSON, and Markdown. Open each downloaded file to confirm it is not empty.

### B. High-risk services agreement — risk detection

Upload `02-high-risk-services.txt`.

Expected result:

- Category: **Service Agreement**.
- Risk score is high.
- Risks include **Potential unlimited liability** and missing provisions such as Termination or Indemnification.
- The payment item should be identified as vague because it has no due date, invoice rule, or amount.

This verifies risk severity, recommendation text, and missing mandatory-clause detection.

### C. Version comparison — changed legal terms

Upload `03-saas-version-1.txt`, then upload `04-saas-version-2.txt`.

1. Open **Compare versions**.
2. Select Version 1 as **Original / baseline** and Version 2 as **Revised version**.
3. Click **Compare**.

Expected changes include Payment Terms, Limitation of Liability, Termination, Intellectual Property, Data Privacy, and Renewal. Read the before/after cards and legal-impact summary. In particular, Version 2 changes Net 30 to Net 60, lengthens the renewal notice deadline, and reduces customer termination flexibility.

### D. Semantic search — concept retrieval

Upload `05-data-privacy-search.txt`.

Open **Semantic search** from the left menu and do this exactly:

1. Click in the large search box.
2. Type `GDPR`, then wait one second. A result card from `05-data-privacy-search.txt` should appear.
3. Click that result. It opens the relevant contract review.
4. Return to search, clear the box, and type `data retention`. A result card showing the **Data Retention** passage should appear.
5. Repeat with `arbitration` and `automatic renewal` after you have uploaded the NDA and both SaaS versions.

The result card displays the document name, a relevance percentage, and the exact evidence excerpt. Search is successful when the excerpt contains the phrase or the closely related legal concept you searched for.

Use these exact expected results:

| Search phrase | Expected evidence |
|---|---|
| `GDPR` | Data Privacy clause in `05-data-privacy-search.txt` |
| `data retention` | Data Retention language in that same file |
| `arbitration` | The NDA's Dispute Resolution/Arbitration clause |
| `late payment` | Payment-related clauses where present |

Open a result and verify its excerpt comes from the displayed contract. The app deliberately limits results and Q&A to uploaded evidence.

### E. Dashboard

### E. Table recognition

1. Upload `06-contract-pricing-table.csv`.
2. Open its review page.
3. Click the **Tables (1)** tab.

Expected result: the four-column pricing table is displayed with Service, Description, Price, and Payment Terms. This also verifies the table-extraction API path used for DOCX tables and compatible native-PDF tables.

### F. Dashboard

Return to **Dashboard** after uploading all six files.

Check that:

- Contracts analyzed is 5 or more.
- Average risk score is greater than zero because the risky contract is present.
- Clause coverage and document mix charts have data.
- Recent contract reviews link to the correct review pages.

### G. Evaluation lab

1. Open **Evaluation**.
2. Click **Load sample**, then **Run benchmark**.
3. Confirm a report appears with Clause Precision, Recall, F1, and latency.

For command-line evaluation, run this from `backend`:

```powershell
python -m app.evaluation.runner --dataset fixtures/sample_evaluation.jsonl
```

The included fixture currently produces 1.0 clause F1, risk accuracy, and missing-clause accuracy with the local rules.

## 4. Run automated regression tests

With the API environment active, from the `backend` folder run:

```powershell
pytest -q
```

These tests use a temporary document repository and verify:

- Upload and analysis
- Contract category and clauses
- Risk and missing-clause detection
- Grounded question answering
- JSON, Markdown, Excel, and PDF exports
- Search, draft comparison, and dashboard metrics
- Evaluation endpoint

Passing result: `2 passed`.

## 5. API testing through Swagger (optional)

Open http://localhost:8000/docs.

Use **POST `/api/v1/documents/analyze`** to upload a test file. Copy the returned `id` and use it in the document, question, and export endpoints. Swagger is useful for verifying the backend independently from the website.

## 6. Test the error messages

These are intentional safety checks:

| Action | Expected result |
|---|---|
| Upload no file, then Start review | “Choose at least one contract.” |
| Upload an image-only/scanned PDF without Tesseract installed | Clear message explaining how to install Tesseract OCR |
| Upload more than 10 files | Clear limit message |
| Search with one character | Clear validation message |
| Compare the same file with itself | “Choose two different reviewed contracts.” |
| Ask a question unsupported by a contract | “I could not find evidence…” rather than an invented answer |

## 7. What is deliberately simplified

The local version gives repeatable, evidence-based results without paid accounts. It supports scanned-document OCR after free Tesseract OCR is installed, but does not bundle it. Multi-user authentication, Celery/Redis queues, MongoDB/Qdrant storage, and a production cloud data architecture remain future deployment integrations.
