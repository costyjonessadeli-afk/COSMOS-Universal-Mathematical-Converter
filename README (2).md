# COSMOS UNIVERSAL MATHEMATICAL PDF TO WORD CONVERTER

A Flask web application for converting mathematical PDFs into editable DOCX documents. It combines PDF layout conversion, scanned-page OCR fallback, optional Mathpix recognition, and a conversion quality report.

## What is implemented

- HTML/CSS/JavaScript upload interface with drag-and-drop, multi-PDF selection, conversion modes and per-file result reports.
- Batch ZIP download containing each converted DOCX and its JSON quality report.
- PySide6 Windows desktop batch interface (`desktop_app.py`) using the same conversion engine.
- Flask backend with upload validation, health endpoint, generated DOCX downloads and configurable upload limit.
- PyMuPDF PDF inspection and page/image metadata.
- `pdf2docx` conversion path for digitally generated PDFs.
- Tesseract OCR fallback for image-only/scanned PDFs, producing editable text.
- Optional Mathpix API integration controlled by environment variables.
- Best-effort LaTeX-to-OMML conversion helper for native Word equations when supported by the installed converter libraries.
- Dockerfile and Docker Compose configuration.
- Basic smoke tests.

## Important technical limitation

This is a functional conversion workflow, not a guarantee of perfect reconstruction for every mathematical document. `pdf2docx` is a general layout converter and does not reliably identify all mathematical structures. Scanned-document OCR may misread fractions, exponents, matrices, handwritten notation and symbols. The current Mathpix hook recognizes page content but does not yet perform reliable region-level equation replacement in the DOCX. The quality report deliberately flags scanned pages instead of claiming equations were verified.

The three UI modes are:
- **Exact layout + editable content**: uses the digital PDF layout converter where possible.
- **Mathematical accuracy**: uses the same safe conversion pipeline; intended as the future specialist-recognition priority.
- **Original appearance**: scanned-page fallback includes a page image reference alongside editable OCR text.

For research or assessment use, proofread the output against the source PDF.

## Local setup (Windows, macOS, Linux)

1. Install Python 3.11.
2. Install Tesseract OCR and ensure `tesseract` is on PATH. On Windows, install the Tesseract executable separately.
3. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows
   .venv\\Scripts\\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env`, set a strong `SECRET_KEY`, and optionally add Mathpix credentials.
6. Start the server:

   ```bash
   python app.py
   ```

7. Open `http://127.0.0.1:5000`.

## Docker

```bash
cp .env.example .env
# Add your secret and optional Mathpix credentials to .env
docker compose up --build
```

Then open `http://localhost:5000`. Uploaded files and outputs are stored in the Docker volume `cosmos_data`.

## Mathpix setup

Create Mathpix API credentials and set:
- `MATHPIX_APP_ID`
- `MATHPIX_APP_KEY`

The integration sends rendered page images to Mathpix. This can incur external API charges and sends document page content to the configured provider. Do not enable it for confidential documents unless your organization approves that data transfer.

## API / operational endpoints

- `GET /` — web interface
- `POST /convert` — multipart form upload (`pdf`) plus `mode` (`balanced`, `math`, `appearance`)
- `GET /download/<job_id>` — generated DOCX
- `GET /health` — health check

## Project structure

```text
cosmos-universal-converter/
├── app.py
├── cosmos/
│   ├── __init__.py
│   ├── routes.py
│   ├── engine.py
│   ├── mathpix.py
│   └── omml.py
├── templates/
│   ├── base.html
│   ├── index.html
│   └── result.html
├── static/
│   ├── style.css
│   └── app.js
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── tests/
```

## Security and deployment checklist

- Set a strong random `SECRET_KEY`.
- Put the service behind HTTPS and a reverse proxy.
- Configure upload limits and persistent storage.
- Add authentication, per-user quotas, rate limiting, malware scanning, retention/deletion policies and background task processing before public multi-user deployment.
- Do not expose Flask's development server to the public internet.
- Protect Mathpix credentials as secrets, never commit `.env`.
- Consider a task queue (Celery/RQ) for large PDFs and configure worker timeouts.

## Roadmap for higher mathematical fidelity

1. Segment each page into text, equation, table and figure regions.
2. Run mathematical OCR per equation crop (Mathpix or an equivalent model).
3. Convert MathML to OMML and insert equations at their detected page coordinates.
4. Reconstruct tables and diagrams as native Word elements where possible.
5. Add side-by-side PDF/DOCX visual comparison and equation confidence review.
6. Build a regression corpus spanning school worksheets through research papers.

This repository is a working foundation with a real PDF-to-DOCX workflow; it does not claim that all roadmap items are already complete.


## Batch conversion

### Web application
Select or drag multiple PDF files into the upload area. Choose one conversion mode and click **Convert selected PDFs to Word**. Each PDF is converted independently. The result page shows success/failure for every file and offers a ZIP download containing all successful DOCX files plus their JSON quality reports. The configured Flask upload-size limit applies to the combined request.

### Windows desktop application
Install the desktop dependencies and start the GUI:

```bash
pip install -r desktop-requirements.txt
python desktop_app.py
```

Use **Add PDF files…** to select multiple PDFs (Ctrl/Shift selection is supported by the operating-system file picker), choose an output folder and conversion mode, then click **Convert all selected PDFs to Word**. A separate DOCX and `.report.json` file is saved for each PDF.
