# COSMOS Universal Mathematical PDF to Word Converter

A Flask web application for PDF-to-DOCX reconstruction, with selectable conversion modes, OCR support and an optional Mathpix mathematical OCR integration.

## What works in this release

- Browser upload and drag-and-drop PDF selection.
- Three conversion modes: layout/editable, math-focused extraction, and appearance-focused.
- PyMuPDF inspection and text extraction.
- pdf2docx layout conversion for digitally generated PDFs.
- Optional Tesseract OCR for scanned pages.
- Optional Mathpix API integration when credentials are configured.
- DOCX output and a conversion quality report.
- Docker deployment configuration.

## Important conversion limitations

PDF is a fixed-layout format; it does not contain the original Word structure. No general converter can guarantee perfect reconstruction of every font, table, diagram, or advanced equation. The layout mode uses pdf2docx as its initial reconstruction engine. Mathpix results are added as an equation appendix, rather than silently replacing source text. OMML conversion is enabled when the supplied Microsoft MathML-to-OMML stylesheet is installed at `cosmos/MML2OMML.XSL`.

For high-stakes mathematical work, compare the DOCX with the source PDF and review flagged pages. Handwriting and complex nested notation may need correction.

## Run locally (Windows, macOS or Linux)

1. Install Python 3.11.
2. Install Tesseract OCR if you need scanned-page OCR. On Windows, install Tesseract and add its executable to PATH.
3. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\\Scripts\\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env`. Add your Mathpix App ID and App Key if you have a Mathpix account. Credentials are optional.
6. Start the server:

   ```bash
   python app.py
   ```

7. Open http://127.0.0.1:5000.

## Run with Docker

```bash
cp .env.example .env
docker compose up --build
```

Open http://localhost:5000. Uploaded and generated files are stored in `storage/`.

## Mathpix integration

Set `MATHPIX_APP_ID` and `MATHPIX_APP_KEY` in `.env`. The integration submits rendered page images to the Mathpix `/v3/text` endpoint. This requires internet access and a valid Mathpix subscription/API entitlement. Do not enable cloud OCR for confidential documents unless permitted by your organization.

## Conversion modes

- **Exact layout & editable content:** pdf2docx reconstruction where possible; editable text and layout take priority.
- **Mathematical accuracy:** text-first reconstruction with OCR on scanned pages when enabled; optional Mathpix equation recognition.
- **Original appearance:** pdf2docx layout-first output; visual fidelity takes priority, but some elements may not be editable.

## Security and production notes

This is a runnable starter deployment, not a hardened public SaaS. Before exposing it to the public internet, add authentication, CSRF protection, per-user storage isolation, rate limiting, background task processing, malware scanning, automatic retention/deletion, HTTPS, and a reverse proxy. Set a strong `SECRET_KEY`. Do not share one deployment with untrusted users without those controls.

## Project structure

```text
COSMOS/
  app.py
  cosmos/
    config.py
    converter.py
    mathpix.py
    omml.py
  templates/index.html
  static/app.js
  static/style.css
  requirements.txt
  Dockerfile
  docker-compose.yml
  .env.example
```
