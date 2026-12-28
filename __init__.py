import os
from flask import Flask
from .routes import bp

def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "change-this-in-production"),
        MAX_CONTENT_LENGTH=int(os.getenv("MAX_UPLOAD_MB", "100")) * 1024 * 1024,
        UPLOAD_FOLDER=os.path.join(app.instance_path, "uploads"),
        OUTPUT_FOLDER=os.path.join(app.instance_path, "outputs"),
        JOB_FOLDER=os.path.join(app.instance_path, "jobs"),
    )
    os.makedirs(app.instance_path, exist_ok=True)
    for key in ("UPLOAD_FOLDER", "OUTPUT_FOLDER", "JOB_FOLDER"):
        os.makedirs(app.config[key], exist_ok=True)
    app.register_blueprint(bp)
    return app
