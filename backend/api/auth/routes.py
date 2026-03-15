from flask import Blueprint, request, jsonify, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
import hashlib
import logging
# relative Imports sind stabiler
from backend.core.config import Config
from backend.db.models import Mitarbeiter, MediaSystemBenutzer

config: Config = Config()
log: logging.Logger = config.get_logger()
bp = Blueprint("auth", __name__)  # wird in der App-Factory unter /api/auth registriert

def _client_ip():
    xff = request.headers.get("X-Forwarded-For")
    return xff.split(",")[0].strip() if xff else request.remote_addr

@bp.post("/login")
def login():
    # JSON bevorzugen, Form als Fallback (für alte Clients)
    data = request.get_json(silent=True) or request.form
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify(error="bad_request", message="username/password erforderlich"), 400

    user = Mitarbeiter.query.filter_by(username=username, personalstatus="eingestellt").first()
    if not user:
        log.info(f"Login fail: unbekannter Nutzer {username} von {_client_ip()}")
        return jsonify(error="Benutzername oder Passwort falsch."), 401

    if hashlib.md5(password.encode("utf-8")).hexdigest() != user.userpwd:
        log.info(f"Login fail: falsches Passwort {username} von {_client_ip()}")
        return jsonify(error="Benutzername oder Passwort falsch."), 401

    # Admin-Flag bestimmen
    is_admin = 0
    ms_user = MediaSystemBenutzer.query.filter_by(MAID=user.MAID).first()
    if ms_user:
        is_admin = int(ms_user.admin or 0)
    if user.FUNKTIONID in current_app.config.get("ADMINFUNKTIONSIDS", []):
        is_admin = 1

    # Session befüllen + flask-login aktivieren
    session["maid"] = user.MAID
    session["username"] = user.username
    session["vorname"] = user.vorname
    session["nachname"] = user.nachname
    session["admin"] = is_admin
    login_user(user)

    log.info(f"Login ok: {username} von {_client_ip()}")

    return jsonify(ok=True, user={
        "maid": user.MAID,
        "username": user.username,
        "vorname": user.vorname,
        "nachname": user.nachname,
        "admin": is_admin
    }), 200

@bp.get("/me")
@login_required
def me():
    return jsonify(user={
        "maid": current_user.MAID,
        "username": current_user.username,
        "vorname": current_user.vorname,
        "nachname": current_user.nachname,
        "admin": int(session.get("admin", 0))
    })

@bp.post("/logout")
@login_required
def logout():
    uname = session.get("username", "Unbekannt")
    log.info(f"Logout: {uname}")
    session.clear()
    logout_user()
    return "", 204
