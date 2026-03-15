import logging
from backend import db
from flask import jsonify, session, request
import traceback
from backend.core.config import Config

config: Config = Config()
log: logging.Logger = config.get_logger()


def not_found_error(e):
    """
    Einheitliche 404-Antwort als JSON.
    Das Frontend zeigt seine eigene 404-Seite.
    """
    log.error(f"NotFound: {str(e)} | MAID: {getattr(request, 'session', {}).get('maid') if hasattr(request, 'session') else None} | URL: {request.url}")
    return jsonify({
        "error": "not_found",
        "message": "Die angeforderte Ressource existiert nicht.",
        "path": request.path,
        "method": request.method
    }), 404


def handle_500_error(e):
    """
    Behandelt 500 interne Serverfehler, indem es einen JSON-Fehler zurückgibt und den Fehler loggt.
    :param e: Die aufgetretene Exception
    :return: JSON Antwort mit Fehlermeldung
    """
    db.session.rollback()
    tb = traceback.format_exc()
    log.error(f"Ein interner Fehler ist aufgetreten: {str(e)}\n\n{str(tb)}\nMAID: {session.get('maid', 0)}")
    return jsonify(success=False, error="Ein interner Fehler ist aufgetreten."), 500


def handle_server_exception(e):
    """
    Behandelt allgemeine Exceptions, indem es einen JSON-Fehler zurückgibt und den Fehler loggt.
    :param e: Die aufgetretene Exception
    :return: JSON Antwort mit Fehlermeldung
    """
    db.session.rollback()
    tb = traceback.format_exc()
    log.error(f"Ein interner Fehler ist aufgetreten: {str(e)}\n\n{str(tb)}\nMAID: {session.get('maid', 0)}")
    return jsonify(success=False, error="Ein interner Fehler ist aufgetreten."), 500
