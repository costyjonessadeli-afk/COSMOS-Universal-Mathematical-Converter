import os, re, shutil, tempfile, logging
from pathlib import Path
import fitz
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from .mathpix import recognize_mathpix
from .omml import latex_to_omml

log = logging.getLogger(__name__)

def _has_text(doc):
    return any(page.get_text("text").strip() for page in doc)

def _ocr_page(page):
    """Return editable OCR text when Tesseract and pytesseract are installed."""
    try:
        import pytesseract
        from PIL import Image
        import io
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        image = Image.open(io.BytesIO(pix.tobytes("png")))
        return pytesseract.image_to_string(image)
    except Exception as exc:
        log.warning("OCR unavailable for page: %s", exc)
        return ""

def _add_text_with_math(docx, text):
    # Keep recognized text editable. Mathpix LaTeX is inserted as native OMML where conversion succeeds.
    p = docx.add_paragraph()
    chunks = re.split(r"(\\\(.+?\\\)|\\\[.+?\\\])", text, flags=re.S)
    for chunk in chunks:
        if not chunk:
            continue
        if chunk.startswith(r"\(") and chunk.endswith(r"\)"):
            latex = chunk[2:-2]
            omml = latex_to_omml(latex)
            if omml is not None:
                p._p.append(omml)
            else:
                p.add_run(latex)
        elif chunk.startswith(r"\[") and chunk.endswith(r"\]"):
            latex = chunk[2:-2]
            omml = latex_to_omml(latex)
            if omml is not None:
                p._p.append(omml)
            else:
                p.add_run(latex)
        else:
            p.add_run(chunk)

def _write_ocr_docx(pdf, output, pages, mode):
    docx = Document()
    for idx, page in enumerate(pages):
        if idx:
            docx.add_page_break()
        text = _ocr_page(page)
        mathpix_text = recognize_mathpix(page)
        if mathpix_text:
            # Mathpix returns LaTeX/text. Prefer it only when it has meaningful output.
            text = mathpix_text
        if text.strip():
            for line in text.splitlines():
                if line.strip():
                    _add_text_with_math(docx, line)
        else:
            docx.add_paragraph("[No selectable text or OCR output detected on this page. Review the source PDF.]")
        if mode == "appearance":
            # Retain a page image as a visual reference in addition to editable OCR text.
            pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(pix.tobytes("png")); image_path = tmp.name
            try:
                docx.add_paragraph("Original page reference:")
                docx.add_picture(image_path, width=Inches(6.2))
            finally:
                os.unlink(image_path)
    docx.save(output)

def convert_pdf(source, output, mode="balanced"):
    """Hybrid conversion: pdf2docx for digitally-generated PDFs; OCR-to-editable-DOCX fallback for scans."""
    pdf = fitz.open(source)
    if pdf.is_encrypted:
        raise ValueError("This PDF is password protected. Unlock it with authorization before uploading.")
    page_count = len(pdf)
    if page_count == 0:
        raise ValueError("The PDF contains no pages.")
    selectable = _has_text(pdf)
    images_before = sum(len(p.get_images(full=True)) for p in pdf)
    tables = 0
    warnings = []
    engine = "pdf2docx"
    if selectable:
        try:
            from pdf2docx import Converter
            cv = Converter(source)
            try:
                cv.convert(output)
            finally:
                cv.close()
            # If mathpix is configured, record that optional recognition is available;
            # conversion remains non-destructive and does not replace uncertain content.
            if os.getenv("MATHPIX_APP_ID") and os.getenv("MATHPIX_APP_KEY"):
                warnings.append("Mathpix credentials detected. Automatic equation-region replacement is not enabled; see the Mathpix integration module.")
        except Exception as exc:
            warnings.append(f"Layout conversion fallback used: {exc}")
            engine = "PyMuPDF text reconstruction"
            _write_ocr_docx(pdf, output, list(pdf), mode)
    else:
        engine = "Tesseract OCR / Mathpix fallback"
        _write_ocr_docx(pdf, output, list(pdf), mode)
        warnings.append("Scanned-page OCR is approximate. Proofread equations, fractions, matrices and symbols.")
        if not (os.getenv("MATHPIX_APP_ID") and os.getenv("MATHPIX_APP_KEY")):
            warnings.append("Mathpix is not configured; set MATHPIX_APP_ID and MATHPIX_APP_KEY to enable its API integration.")
    pdf.close()
    if not os.path.exists(output) or os.path.getsize(output) == 0:
        raise RuntimeError("The conversion engine did not produce a DOCX file.")
    return {
        "pages_processed": page_count,
        "equations_identified": "Not reliably measurable by the current engine",
        "images_preserved": images_before if selectable else ("Embedded as page references only in Original Appearance mode" if mode == "appearance" else "Not reliably measurable"),
        "tables_identified": tables,
        "pages_requiring_review": list(range(1, page_count + 1)) if not selectable else [],
        "recognition_warnings": warnings,
        "conversion_errors": [],
        "engine": engine,
        "mode": mode,
        "output_bytes": os.path.getsize(output),
        "notes": "Digital PDFs use pdf2docx layout reconstruction. Scanned PDFs use editable OCR text; mathematical OCR quality depends on Tesseract/Mathpix and requires human review."
    }
