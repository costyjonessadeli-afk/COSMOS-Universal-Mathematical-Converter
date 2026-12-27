import base64, requests

MATHPIX_URL = "https://api.mathpix.com/v3/text"

def recognize_mathpix(image_bytes, app_id, app_key):
    """Return Mathpix result objects for a rendered page image."""
    payload = {
        "src": "data:image/png;base64," + base64.b64encode(image_bytes).decode("ascii"),
        "formats": ["text", "latex_styled"],
        "ocr_options": {"math_inline_delimiters": ["$", "$"], "math_display_delimiters": ["$$", "$$"]}
    }
    response = requests.post(
        MATHPIX_URL, json=payload,
        headers={"app_id": app_id, "app_key": app_key, "Content-type": "application/json"},
        timeout=90
    )
    response.raise_for_status()
    data = response.json()
    # The API may return one page-level LaTeX string; normalize to a list.
    latex = data.get("latex_styled") or data.get("text")
    return [{"latex_styled": latex}] if latex else []
