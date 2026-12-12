import os
from flask import Flask, send_from_directory
from flask_cors import CORS
from config import Config
from .extensions import db, bcrypt, limiter
from .routes import api

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FRONTEND_DIST = os.path.join(ROOT_DIR, "frontend", "dist")

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app, supports_credentials=True, origins=["http://localhost:5173", "http://127.0.0.1:5173"])
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.init_app(app)
    bcrypt.init_app(app)
    limiter.init_app(app)
    app.register_blueprint(api)
    with app.app_context():
        db.create_all()

    @app.errorhandler(413)
    def too_large(_error):
        return {"error": "Upload is too large. Maximum image size is 6 MB."}, 413

    @app.get("/api/health")
    def health():
        return {"status": "ok", "service": "HypeLens AI API"}

    # Serve compiled React UI and API from the same Flask server.
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_frontend(path):
        if path.startswith("api/"):
            return {"error": "API endpoint not found."}, 404
        requested = os.path.join(FRONTEND_DIST, path)
        if path and os.path.isfile(requested):
            return send_from_directory(FRONTEND_DIST, path)
        index_file = os.path.join(FRONTEND_DIST, "index.html")
        if os.path.isfile(index_file):
            return send_from_directory(FRONTEND_DIST, "index.html")
        return ("Frontend build not found. Run START_HYPELENS.bat to install and build the app.", 503)
    return app
