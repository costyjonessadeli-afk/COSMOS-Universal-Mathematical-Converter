import os, uuid, json, zipfile
from flask import Blueprint, current_app, render_template, request, redirect, url_for, flash, send_file, jsonify
from werkzeug.utils import secure_filename
from .engine import convert_pdf

bp = Blueprint("main", __name__)
ALLOWED = {".pdf"}

@bp.get("/")
def index():
    return render_template("index.html")

@bp.post("/convert")
def convert():
    uploads = request.files.getlist("pdfs")
    # Backward compatibility for older forms/API clients using the single-file field.
    if not uploads or not any(f.filename for f in uploads):
        uploads = request.files.getlist("pdf")
    uploads = [f for f in uploads if f and f.filename]
    if not uploads:
        flash("Choose at least one PDF file.", "error")
        return redirect(url_for("main.index"))
    mode = request.form.get("mode", "balanced")
    if mode not in {"balanced", "math", "appearance"}:
        mode = "balanced"

    batch_id = uuid.uuid4().hex
    results = []
    used_names = set()
    for index, uploaded in enumerate(uploads, start=1):
        original = secure_filename(uploaded.filename) or f"document-{index}.pdf"
        if os.path.splitext(original)[1].lower() not in ALLOWED:
            results.append({"filename": original, "ok": False, "error": "Only PDF files are accepted."})
            continue
        file_id = uuid.uuid4().hex
        source = os.path.join(current_app.config["UPLOAD_FOLDER"], f"{file_id}.pdf")
        output = os.path.join(current_app.config["OUTPUT_FOLDER"], f"{file_id}.docx")
        uploaded.save(source)
        try:
            report = convert_pdf(source, output, mode=mode)
            output_name = os.path.splitext(original)[0] + ".docx"
            if output_name.lower() in used_names:
                output_name = f"{os.path.splitext(original)[0]}_{index}.docx"
            used_names.add(output_name.lower())
            report_path = os.path.join(current_app.config["JOB_FOLDER"], f"{file_id}.json")
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2)
            results.append({"filename": original, "ok": True, "output_name": output_name,
                            "job_id": file_id, "report": report})
        except Exception as exc:
            current_app.logger.exception("Conversion failed for %s", original)
            results.append({"filename": original, "ok": False, "error": str(exc)})
        finally:
            try:
                os.remove(source)
            except OSError:
                pass

    successful = [r for r in results if r["ok"]]
    if not successful:
        flash("None of the selected PDFs could be converted. Check that the files are valid PDFs.", "error")
        return render_template("batch_result.html", results=results, batch_id=None, mode=mode)

    archive_path = os.path.join(current_app.config["OUTPUT_FOLDER"], f"{batch_id}-converted.zip")
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for result in successful:
            archive.write(os.path.join(current_app.config["OUTPUT_FOLDER"], f"{result['job_id']}.docx"), result["output_name"])
            archive.writestr(result["output_name"] + ".report.json", json.dumps(result["report"], indent=2))
    return render_template("batch_result.html", results=results, batch_id=batch_id, mode=mode)

@bp.get("/download/<job_id>")
def download(job_id):
    path = os.path.join(current_app.config["OUTPUT_FOLDER"], f"{job_id}.docx")
    if not os.path.isfile(path):
        return "File not found or expired.", 404
    return send_file(path, as_attachment=True, download_name="COSMOS-converted.docx")

@bp.get("/download-batch/<batch_id>")
def download_batch(batch_id):
    path = os.path.join(current_app.config["OUTPUT_FOLDER"], f"{batch_id}-converted.zip")
    if not os.path.isfile(path):
        return "Batch archive not found or expired.", 404
    return send_file(path, as_attachment=True, download_name="COSMOS-converted-documents.zip")

@bp.get("/health")
def health():
    return jsonify(status="ok", application="COSMOS Universal Mathematical PDF to Word Converter")
