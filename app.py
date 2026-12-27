import os, uuid, json, logging, shutil
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file, abort
from werkzeug.utils import secure_filename
from cosmos.converter import convert_pdf
from cosmos.config import Config

app = Flask(__name__)
app.config.from_object(Config)
Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
Path(app.config["OUTPUT_FOLDER"]).mkdir(parents=True, exist_ok=True)
Path(app.config["JOB_FOLDER"]).mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("cosmos")

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/api/convert")
def api_convert():
    if "pdf" not in request.files:
        return jsonify(error="Choose a PDF file."), 400
    f = request.files["pdf"]
    if not f.filename or not f.filename.lower().endswith(".pdf"):
        return jsonify(error="Only PDF files are supported."), 400
    job_id = uuid.uuid4().hex
    safe = secure_filename(f.filename) or "document.pdf"
    job_dir = Path(app.config["JOB_FOLDER"]) / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    source = job_dir / safe
    f.save(source)
    mode = request.form.get("mode", "balanced")
    if mode not in {"balanced", "math", "appearance"}:
        mode = "balanced"
    try:
        result = convert_pdf(
            source, job_dir, mode=mode,
            use_ocr=request.form.get("ocr") == "true",
            mathpix_app_id=app.config.get("MATHPIX_APP_ID"),
            mathpix_app_key=app.config.get("MATHPIX_APP_KEY")
        )
        output_name = f"{Path(safe).stem}_COSMOS.docx"
        output_path = Path(app.config["OUTPUT_FOLDER"]) / f"{job_id}_{output_name}"
        shutil.copy2(result["docx_path"], output_path)
        report_path = Path(app.config["OUTPUT_FOLDER"]) / f"{job_id}_report.json"
        report_path.write_text(json.dumps(result["report"], indent=2), encoding="utf-8")
        return jsonify(
            job_id=job_id, filename=output_name,
            download_url=f"/api/download/{job_id}",
            report=result["report"]
        )
    except Exception as exc:
        log.exception("Conversion failed")
        return jsonify(error=f"Conversion failed: {exc}"), 500

@app.get("/api/download/<job_id>")
def download(job_id):
    matches = list(Path(app.config["OUTPUT_FOLDER"]).glob(f"{job_id}_*.docx"))
    if not matches:
        abort(404)
    return send_file(matches[0], as_attachment=True, download_name=matches[0].name.split("_", 1)[1])

@app.get("/api/health")
def health():
    return jsonify(status="ok", app="COSMOS", version="1.0.0")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
