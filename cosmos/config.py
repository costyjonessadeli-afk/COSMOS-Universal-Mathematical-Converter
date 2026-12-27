import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-this-in-production")
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "100")) * 1024 * 1024
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "storage" / "uploads"))
    OUTPUT_FOLDER = os.getenv("OUTPUT_FOLDER", str(BASE_DIR / "storage" / "outputs"))
    JOB_FOLDER = os.getenv("JOB_FOLDER", str(BASE_DIR / "storage" / "jobs"))
    MATHPIX_APP_ID = os.getenv("MATHPIX_APP_ID")
    MATHPIX_APP_KEY = os.getenv("MATHPIX_APP_KEY")
