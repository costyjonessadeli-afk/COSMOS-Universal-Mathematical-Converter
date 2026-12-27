from pathlib import Path
import io, os, re, base64, logging
import fitz
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from pdf2docx import Converter
from PIL import Image
from .mathpix import recognize_mathpix
from .omml import latex_to_omml

log = logging.getLogger("cosmos.converter")

def _page_has_text(page):
    return len((page.get_text("text") or "").strip()) > 20

def _extract_page_text(page):
    # Preserve reading order as provided by MuPDF; block layout is a practical fallback.
    blocks = page.get_text("blocks", sort=True)
    return [str(b[4]).strip() for b in blocks if len(b) > 4 and str(b[4]).strip()]

def _insert_equation(doc, latex):
    try:
        omml = latex_to_omml(latex)
        if omml:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p._p.append(parse_xml(omml))
            return True
    except Exception:
        log.exception("Could not create OMML equation")
    return False

def _ocr_page(page, dpi=250):
    pix = page.get_pixmap(matrix=fitz.Matrix(dpi/72, dpi/72), alpha=False)
    return pix.tobytes("png")

def _tesseract_text(image_bytes):
    try:
        import pytesseract
        image = Image.open(io.BytesIO(image_bytes))
        return pytesseract.image_to_string(image)
    except Exception as e:
        return ""

def convert_pdf(pdf_path, work_dir, mode="balanced", use_ocr=False,
                mathpix_app_id=None, mathpix_app_key=None):
    pdf_path = Path(pdf_path)
    work_dir = Path(work_dir)
    doc = fitz.open(pdf_path)
    if doc.is_encrypted:
        raise ValueError("This PDF is password protected. Remove the password or add authorized password handling.")
    report = {
        "source": pdf_path.name, "pages_processed": len(doc),
        "equations_identified": 0, "images_preserved": 0,
        "tables_identified": 0, "pages_requiring_review": [],
        "warnings": [], "errors": [], "mode": mode
    }

    # Try pdf2docx first for native text, tables and positioned content.
    # Math-first mode uses a structured reconstruction pass instead.
    output = work_dir / (pdf_path.stem + ".docx")
    used_pdf2docx = False
    if mode in ("balanced", "appearance"):
        try:
            cv = Converter(str(pdf_path))
            cv.convert(str(output), start=0, end=None)
            cv.close()
            used_pdf2docx = output.exists() and output.stat().st_size > 500
        except Exception as e:
            report["warnings"].append(f"pdf2docx layout conversion fallback used: {e}")
    if not used_pdf2docx:
        word = Document()
        for section in word.sections:
            section.top_margin = Inches(0.65)
            section.bottom_margin = Inches(0.65)
            section.left_margin = Inches(0.7)
            section.right_margin = Inches(0.7)
        for page_no, page in enumerate(doc, start=1):
            text_blocks = _extract_page_text(page)
            if not _page_has_text(page) and use_ocr:
                image_bytes = _ocr_page(page)
                text = _tesseract_text(image_bytes)
                if text.strip():
                    text_blocks = [text]
                else:
                    report["pages_requiring_review"].append(page_no)
                    report["warnings"].append(f"Page {page_no}: OCR returned no text.")
            elif not _page_has_text(page):
                report["pages_requiring_review"].append(page_no)
                report["warnings"].append(f"Page {page_no}: scanned page; enable OCR or configure Mathpix.")
            for block in text_blocks:
                for line in block.splitlines():
                    line = line.strip()
                    if line:
                        p = word.add_paragraph(line)
                        p.paragraph_format.space_after = Pt(3)
            if page_no < len(doc):
                word.add_page_break()
        word.save(output)

    # Mathpix integration point: extract equation-like regions from rendered page.
    # Mathpix credentials are optional; no request is made without both keys.
    if mathpix_app_id and mathpix_app_key:
        try:
            math_doc = Document()
            for page_no, page in enumerate(doc, start=1):
                png = _ocr_page(page, dpi=220)
                expressions = recognize_mathpix(png, mathpix_app_id, mathpix_app_key)
                for expression in expressions:
                    latex = expression.get("latex_styled") or expression.get("latex") or ""
                    if latex.strip() and _insert_equation(math_doc, latex):
                        report["equations_identified"] += 1
                if expressions:
                    report["warnings"].append(
                        f"Page {page_no}: recognized equations are supplied in an equations appendix for review."
                    )
            if report["equations_identified"]:
                target = Document(output)
                target.add_page_break()
                target.add_heading("COSMOS – Recognized Equations", level=1)
                for p in math_doc.paragraphs:
                    target._body._element.append(p._p)
                target.save(output)
        except Exception as e:
            report["warnings"].append(f"Mathpix processing was unavailable: {e}")
    elif use_ocr:
        report["warnings"].append("Mathpix is not configured; general OCR does not reliably reconstruct mathematical notation.")

    # Report basic preservation stats.
    for page in doc:
        report["images_preserved"] += len(page.get_images(full=True))
        try:
            report["tables_identified"] += len(page.find_tables().tables)
        except Exception:
            pass
    if used_pdf2docx:
        report["warnings"].append("Layout-first pdf2docx conversion was used. Mathematical equations may require manual verification.")
    if mode == "math":
        report["warnings"].append("Math mode prioritizes readable extracted text and equation OCR; exact page geometry is not the priority.")
    if mode == "appearance":
        report["warnings"].append("Appearance mode prioritizes layout; some PDF elements may remain non-editable.")
    report["warnings"].append("This is an automated reconstruction. Compare the DOCX with the source PDF, especially complex equations and scanned pages.")
    report["docx_path"] = str(output)
    doc.close()
    return {"docx_path": str(output), "report": report}
