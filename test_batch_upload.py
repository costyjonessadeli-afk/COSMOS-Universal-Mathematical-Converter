import io
import fitz
from cosmos import create_app

def make_pdf():
    doc=fitz.open(); page=doc.new_page(); page.insert_text((72,72),"COSMOS batch test"); data=doc.tobytes(); doc.close(); return data

def test_multiple_pdf_uploads_create_batch_archive(tmp_path):
    app=create_app(); app.config.update(TESTING=True)
    client=app.test_client(); pdf=make_pdf()
    response=client.post("/convert", data={
        "mode":"balanced",
        "pdfs":[(io.BytesIO(pdf),"first.pdf"),(io.BytesIO(pdf),"second.pdf")]
    }, content_type="multipart/form-data")
    assert response.status_code == 200
    assert b"first.pdf" in response.data and b"second.pdf" in response.data
    assert b"Download all" in response.data
