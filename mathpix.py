"""Optional Mathpix integration point. Credentials are read from environment variables."""
import os, base64, requests, fitz

def recognize_mathpix(page):
    app_id, app_key = os.getenv("MATHPIX_APP_ID"), os.getenv("MATHPIX_APP_KEY")
    if not app_id or not app_key:
        return ""
    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
    data = base64.b64encode(pix.tobytes("png")).decode("ascii")
    response = requests.post(
        "https://api.mathpix.com/v3/text",
        headers={"app_id": app_id, "app_key": app_key, "Content-type": "application/json"},
        json={"src": "data:image/png;base64," + data, "formats": ["text", "latex_styled"], "ocr_formats": ["text", "mathml"], "rm_spaces": True},
        timeout=90,
    )
    response.raise_for_status()
    payload = response.json()
    return payload.get("text", "") or payload.get("latex_styled", "")
