import logging

from flask import jsonify, session, request
from flask_login import login_required

from . import admin_bp
from .utils import istAdminOderInhaberProfilgruppe, istAdminOderInhaberStationsgruppe, admin_required
from backend.core.config import Config
from backend.services import berechtigung_service

config = Config()
log: logging.Logger = config.get_logger()
log.debug(f"admin.berechtigungen routes {__name__}")

@admin_bp.route("/getGruppenBerechtigungen/<string:gruppe>", methods=["GET"])
@login_required
@admin_required
def getGruppenBerechtigungen(gruppe: str):
    """
    Ruft die Berechtigungen für eine bestimmte Gruppe ab.
    """
    intMaid = session["maid"]
    modus = request.args.get("modus", None)

    if not modus or modus not in ["stationsgruppe", "profilgruppe"]:
        log.warning(f"Keinen oder fehlerhaften Modus angegeben: '{modus}' (MAID: {intMaid})")
        return jsonify(success=False, error="Interner Fehler"), 500

    if modus == "stationsgruppe" and not istAdminOderInhaberStationsgruppe(gruppe):
        log.warning(f"Bereich '{gruppe}' (stationsgruppe) nicht für {intMaid} freigegeben.")
        return jsonify(success=False, error="Dieser Bereich ist nicht für dich freigegeben.")
    elif modus == "profilgruppe" and not istAdminOderInhaberProfilgruppe(gruppe):
        log.warning(f"Bereich '{gruppe}' (profilgruppe) nicht für {intMaid} freigegeben.")
        return jsonify(success=False, error="Dieser Bereich ist nicht für dich freigegeben.")

    try:
        nutzerdaten = berechtigung_service.get_group_permissions(gruppe, modus)
        if nutzerdaten is None:
            return jsonify(success=False, error=f"{modus} nicht gefunden"), 404
        return jsonify(success=True, nutzerdaten=nutzerdaten)
    except Exception:
        return jsonify(success=False, error="Fehler beim Abrufen der Nutzerdaten"), 500


@admin_bp.route("/updateGruppenBerechtigungen", methods=["POST"])
@login_required
@admin_required
def updateGruppenBerechtigungen():
    """
    Aktualisiert die Berechtigungen für eine spezifische Gruppe.
    """
    intMaid = session["maid"]
    data = request.get_json()
    profilgruppe = data.get("profilgruppe")
    stationsgruppe = data.get("stationsgruppe")
    lst_nutzerdaten = data.get("nutzerdaten")

    if not profilgruppe and stationsgruppe:
        modus = "stationsgruppe"
        gruppe_bezeichner = stationsgruppe
    elif profilgruppe and not stationsgruppe:
        modus = "profilgruppe"
        gruppe_bezeichner = profilgruppe
    else:
        log.warning(f"Weder Stationsgruppe, noch Profilgruppe vorhanden (MAID: {intMaid})")
        return jsonify(success=False, error="Weder Stationsgruppe, noch Profilgruppe vorhanden.")

    # Berechtigungsprüfung
    if modus == "profilgruppe" and not istAdminOderInhaberProfilgruppe(profilgruppe):
        log.warning(f"Keine Berechtigung für Profilgruppe '{profilgruppe}' (MAID: {intMaid})")
        return jsonify(success=False, error="Unzureichende Berechtigungen.")
    elif modus == "stationsgruppe" and not istAdminOderInhaberStationsgruppe(stationsgruppe):
        log.warning(f"Keine Berechtigung für Stationsgruppe '{stationsgruppe}' (MAID: {intMaid})")
        return jsonify(success=False, error="Unzureichende Berechtigungen.")

    try:
        berechtigung_service.update_group_permissions(modus, gruppe_bezeichner, lst_nutzerdaten, intMaid)
        return jsonify(success=True, message="Berechtigungen aktualisiert.")
    except ValueError as e:
        return jsonify(success=False, error=str(e)), 404
    except Exception:
        return jsonify(success=False, error="Fehler beim Speichern der Berechtigungen."), 500
