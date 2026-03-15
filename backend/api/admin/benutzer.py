import logging
from flask import jsonify, session, request
from flask_login import login_required
from . import admin_bp
from .utils import admin_required
from ...services import benutzer_service

from backend.core.config import Config

config = Config()
log: logging.Logger = config.get_logger()
log.debug(f"admin.benutzer routes {__name__}")


### Benutzerverwaltung START ###


@admin_bp.route("/getEmployees", methods=["GET"])
@login_required
@admin_required
def get_employees():
    """
    Ruft eine Liste der aktuellen Mitarbeiter ab, die eingestellt sind und eine MAID ungleich 0 haben.
    Begrenzung auf maximal 100 Einträge. Nur für Administratoren zugänglich.

    :return: JSON-Antwort mit einer Liste von Mitarbeitern (MAID, Vorname, Nachname) und einem Erfolgsstatus.
    """
    intMaid = session.get("maid")
    try:
        employee_data = benutzer_service.get_employees()
        return jsonify(success=True, employees=employee_data), 200
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        log.error(f"Fehler beim Holen der Benutzer: {e}\n{tb}\nMAID: {intMaid}")
        return jsonify(success=False, error="Fehler beim Holen aller Benutzer"), 500


@admin_bp.route("/getSystemUsers", methods=["GET"])
@login_required
@admin_required
def get_system_users():
    """
    Ruft eine Liste der Systembenutzer ab, einschließlich ihrer MAID, Vornamen, Nachnamen
    und Rollen (Admin oder Standard).
    Begrenzung auf maximal 50 Einträge. Nur für Administratoren zugänglich.

    :return: JSON-Antwort mit einer Liste von Systembenutzern und einem Erfolgsstatus.
    """
    intMaid = session.get("maid")
    try:
        user_data = benutzer_service.get_system_users()
        return jsonify(success=True, users=user_data), 200
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        log.error(f"Fehler beim Holen der system_user: {e}\n{tb}\nMAID: {intMaid}")
        return jsonify(success=False, error=f"Fehler beim Holen der Benutzer"), 500


@admin_bp.route("/deleteSystemUser/<int:maid>", methods=["DELETE"])
@login_required
@admin_required
def delete_system_user(maid):
    """
    Löscht einen Systembenutzer anhand der MAID. Nur für Administratoren zugänglich.

    :param maid: Die MAID des zu löschenden Benutzers.
    :return: JSON-Antwort mit einem Erfolgs- oder Fehlermeldung.
    """
    intMaid = session.get("maid")
    try:
        if benutzer_service.delete_system_user(maid):
            log.info(f"Benutzer \"{maid}\" von {intMaid} gelöscht.")
            return jsonify(success=True, message="Benutzer erfolgreich gelöscht."), 200
        else:
            log.error(f"Benutzer \"{maid}\" nicht gefunden, von MAID: {intMaid}.")
            return jsonify(success=False, error="Benutzer nicht gefunden."), 404
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        log.error(f"Fehler beim Löschen des Benutzers {maid}: {e}\n{tb}\nMAID: {intMaid}")
        return jsonify(success=False, error=f"Fehler beim Löschen des Benutzers {maid}"), 500


@admin_bp.route("/changeUserRole", methods=["POST"])
@login_required
@admin_required
def change_user_role():
    """
    Ändert die Rolle eines Systembenutzers (Admin oder Standard). Nur für Administratoren zugänglich.

    :return: JSON-Antwort mit einem Erfolgs- oder Fehlermeldung.
    """
    intMaid = session.get("maid")
    data = request.get_json(silent=True) or {}
    try:
        maid = data.get('MAID')
        admin_val = data.get('admin', 0)
        is_admin = bool(int(admin_val))
        if maid is None:
            return jsonify(success=False, error="MAID fehlt"), 400

        if benutzer_service.change_user_role(maid, is_admin):
            log.info(f"Benutzer \"{maid}\" von {intMaid} angepasst, Admin={is_admin}.")
            return jsonify(success=True, message="Rolle erfolgreich geändert."), 200
        else:
            log.error(f"Benutzer \"{maid}\" nicht gefunden, von MAID: {intMaid}.")
            return jsonify(success=False, error="Benutzer nicht gefunden."), 404
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        maid = data.get('MAID', 'Keine MAID gefunden')
        log.error(f"Fehler beim Ändern der Benutzerrolle von {maid}: {e},{tb},auslösende MAID: {intMaid}")
        return jsonify(success=False, error=f"Fehler beim Ändern der Benutzerrolle von {maid}"), 500


@admin_bp.route("/addSystemUser", methods=["POST"])
@login_required
@admin_required
def add_system_user():
    """
    Fügt einen neuen Systembenutzer hinzu. Nur für Administratoren zugänglich.

    :return: JSON-Antwort mit einem Erfolgs- oder Fehlermeldung.
    """
    intMaid = session.get("maid")
    data = request.get_json(silent=True) or {}
    maid = data.get('MAID')
    if maid is None:
        return jsonify(success=False, error="Fehlende MAID"), 400
    try:
        is_admin = data.get("admin", 0)
        new_user = benutzer_service.add_system_user(maid, is_admin)
        if new_user is None:
            return jsonify(success=False, error="Benutzer existiert bereits"), 400

        return jsonify(success=True, message="Benutzer erfolgreich hinzugefügt."), 200
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        log.error(f"Fehler beim Hinzufügen des Benutzers {maid}: {e}\n{tb}\nMAID: {intMaid}")
        return jsonify(success=False, error="Fehler beim Hinzufügen des Benutzers"), 500


@admin_bp.route("/searchSystemUsers", methods=["POST"])
@login_required
@admin_required
def search_system_users():
    """
    Sucht nach Systembenutzern basierend auf einer Suchanfrage (MAID, Vorname, Nachname).
    Nur für Administratoren zugänglich.

    :return: JSON-Antwort mit einer Liste der gefundenen Systembenutzer und einem Erfolgsstatus.
    """
    intMaid = session.get("maid")
    data = request.get_json(silent=True) or {}
    search_query = data.get("query")
    if search_query is None:
        return jsonify(success=False, error="Suchanfrage fehlt"), 400
    try:
        users = benutzer_service.search_system_users(search_query)
        return jsonify(success=True, users=users), 200
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        log.error(f"Fehler bei in search_system_users search_query={search_query}: {e}, {tb}, MAID: {intMaid}")
        return jsonify(success=False, error=str(e)), 500


@admin_bp.route("/searchEmployees", methods=["POST"])
@login_required
@admin_required
def search_employees():
    """
    Sucht nach Mitarbeitern basierend auf einer Suchanfrage (MAID, Vorname, Nachname).
    Nur für Administratoren zugänglich.

    :return: JSON-Antwort mit einer Liste der gefundenen Mitarbeiter und einem Erfolgsstatus.
    """
    intMaid = session.get("maid")
    data = request.get_json(silent=True) or {}
    search_query = data.get('query')
    if search_query is None:
        return jsonify(success=False, error="Suchanfrage fehlt"), 400
    try:
        results = benutzer_service.search_employees(search_query)
        return jsonify(success=True, employees=results), 200
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        log.error(f"Fehler bei in search_employees search_query={search_query}: {e}, {tb}, MAID: {intMaid}")
        return jsonify(success=False, error=str(e)), 500

### Benutzerverwaltung ENDE ###

