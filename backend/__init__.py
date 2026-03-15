#!/usr/bin/python3
import os
import logging
from flask import Flask, jsonify
from flask_login import LoginManager
from werkzeug.middleware.proxy_fix import ProxyFix

from backend.core.config import FlaskConfig, Config
from backend.db.database import db
from backend.db.models import Mitarbeiter

config = Config()
log: logging.Logger = config.get_logger()
config.log_config()

login_manager = LoginManager()
# Bei API-only bitte KEINE Redirects zur Login-Seite:
login_manager.login_view = None
login_manager.login_message = None

@login_manager.user_loader
def load_user(user_id):
    return Mitarbeiter.query.get(int(user_id))


def create_app(config_class=FlaskConfig, test: bool = False):
    # Keine Templates/Statics mehr am Backend
    app = Flask(__name__, static_folder=None, template_folder=None)
    app.config.from_object(config_class)

    if test:
        app.config["TEST"] = True

    # Sessions/Cookies etwas strenger voreinstellen (anpassen nach Bedarf)
    app.config.setdefault("SESSION_COOKIE_SAMESITE", "Lax")
    app.config.setdefault("SESSION_COOKIE_SECURE", True)

    # Ohne das denkt Flask, die Anfrage kommt von localhost via HTTP.
    # Folge: 'Secure'-Cookies werden blockiert und Redirects landen auf http:// statt https://.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # CORS nur im Dev nötig (Vite auf anderem Port). In Prod über Nginx gleicher Origin → CORS aus.
    # Standard: CORS aus (0), da Nginx in Prod das regelt.
    # Für lokale Dev: Setze ENABLE_CORS=1 in der .env
    if os.getenv("ENABLE_CORS", "0") == "1":
        try:
            # Import NUR HIER, damit die App auch ohne das Paket startet
            from flask_cors import CORS
            CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)
            log.info("CORS aktiviert (Dev Mode)")
        except ImportError:
            log.warning("ENABLE_CORS=1 gesetzt, aber 'flask-cors' Modul fehlt!")

    # Extensions
    db.init_app(app)
    login_manager.init_app(app)

    # Einheitliche No-Cache Header für API-Responses
    @app.after_request
    def add_cache_control_header(response):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    # Flask-Login: statt Redirects JSON 401 liefern
    @login_manager.unauthorized_handler
    def _unauth():
        log.info(f"Unauthorized!...")
        return jsonify(error="unauthorized"), 401

    # Blueprints NUR unter /api registrieren
    from .api.admin import admin_bp
    from .api.mediapc.routes import bp as mediapc_bp
    from .api.auth.routes import bp as auth_bp
    from .api.aktuellerStand.routes import aktueller_stand_bp

    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(mediapc_bp, url_prefix="/api/mediapc")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(aktueller_stand_bp, url_prefix="/api/aktueller-stand")

    # Healthcheck, praktisch für Compose/Ingress
    @app.get("/api/healthz")
    def health():
        return jsonify(status="ok")

    from backend.api.error.routes import handle_500_error, not_found_error, handle_server_exception

    app.register_error_handler(Exception, handle_server_exception)
    app.register_error_handler(404, not_found_error)
    app.register_error_handler(500, handle_500_error)

    return app
