import os
import shutil
import traceback
from datetime import datetime
from urllib.parse import unquote

from flask import request, jsonify, current_app, session, g
from flask_login import login_required
from werkzeug.utils import secure_filename
import logging
from backend import db
from backend.services.profiles.files import handle_folder_upload, handle_single_file_upload
from backend.services.profiles import service as profile_service
from backend.integrations.storage.s3 import get_s3_connection, get_profile_bucket_name

from . import admin_bp
from .utils import istAdminoderhatZugriffAufProfilgruppe, istAdminoderhatZugriffaufStationsgruppe, check_profile_access

from backend.core.config import Config

config = Config()
log: logging.Logger = config.get_logger()
log.debug(f"admin.profilgruppen routes {__name__}")

@admin_bp.route("/getProfiles", methods=["GET"])
@login_required
def getProfiles():
    profilnamen = profile_service.get_profiles_for_user(session["maid"], session["admin"])
    return jsonify(success=True, profiles=profilnamen)


@admin_bp.route("/getProfileDetails/<string:profilgruppe>", methods=["GET"])
@login_required
@check_profile_access
def getProfileDetails(profilgruppe):
    """
    Liefert Details zu einer spezifischen Profilgruppe.
    """
    # Dank Decorator nutzen wir den sauberen, geprüften Namen aus g.profilgruppe
    try:
        data = profile_service.get_profile_details_data(g.profilgruppe)

        return jsonify(
            success=True,
            details=data["details"],
            clientgruppen=data["clientgruppen"]
        )
    except Exception as e:
        log.error(f"Fehler beim Laden der Profildetails für '{g.profilgruppe}': {e}\n{traceback.format_exc()}")
        return jsonify(success=False, error="Interner Fehler beim Laden der Details"), 500


@admin_bp.route("/saveProfilgruppenzuClientgruppenZuordnung", methods=["POST"])
@login_required
@check_profile_access
def saveProfilgruppenzuClientgruppenZuordnung():
    intMaid = session["maid"]
    data = request.get_json()
    CGID = data.get("CGID")
    zugeordnet = data.get("zugeordnet")

    profilgruppe = profile_service.get_profile_group_by_name(g.profilgruppe)
    if not profilgruppe:
        return jsonify(success=False, error="Profilgruppe nicht gefunden"), 404

    clientgruppe = profile_service.get_clientgruppe_by_cgid(CGID)
    if not clientgruppe:
        return jsonify(success=False, error="Clientgruppe nicht gefunden"), 404

    if not istAdminoderhatZugriffaufStationsgruppe(clientgruppe.clientgruppenname):
        log.error(f"Benutzer {intMaid} hat keinen Zugriff auf Clientgruppe {CGID}")
        return jsonify(success=False,
                       error=f"Stationsgruppe '{clientgruppe.clientgruppenname}' nicht für dich freigegeben"), 403

    try:
        profile_service.toggle_clientgroup_assignment(CGID, profilgruppe.PGID, intMaid, zugeordnet)
        log.info(f"Zuordnungsstatus für CGID {CGID} geändert, MAID: {intMaid}")
        aktion = "hinzugefügt" if zugeordnet else "entfernt"
        return jsonify(success=True, message=f"Zuordnung {aktion}")
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler bei Zuordnungsänderung: {e}", exc_info=True)
        return jsonify(success=False, error="Fehler bei Zuordnungsänderung"), 500


@admin_bp.route("/saveProfileDetails", methods=["POST"])
@login_required
@check_profile_access
def saveProfileDetails():
    """
    Speichert die Detailänderungen an Profilplänen.
    """
    data = request.get_json()
    if not data or not isinstance(data, list):
        return jsonify(success=False, error="Ungültige Daten"), 400

    already_pushed = request.args.get("already_pushed", "false").lower() == "true"

    try:
        # Orchestrierung: Die Route ruft nur noch den Service auf!
        success, message = profile_service.save_profile_details(
            profilgruppenname=g.profilgruppe,
            data=data,
            maid=session["maid"],
            already_pushed=already_pushed
        )

        if success:
            return jsonify(success=True, message=message)
        return jsonify(success=False, error=message)

    except Exception as e:
        log.error(f"Kritischer Fehler in saveProfileDetails-Route: {e}")
        return jsonify(success=False, error="Interner Fehler"), 500


@admin_bp.route("/deleteProfilgruppe", methods=["DELETE"])
@login_required
@check_profile_access
def deleteProfilgruppe():
    profilgruppenname = g.profilgruppe
    intMaid = session["maid"]

    profilgruppe = profile_service.get_profile_group_by_name(profilgruppenname)

    strProfilgruppenOrdner = profilgruppe.gruppenordner
    if not strProfilgruppenOrdner:
        return jsonify(success=False, error=f"Profilgruppenordner nicht gefunden"), 400

    # 1. DB aufräumen
    try:
        profile_service.delete_profile_group_db_data(profilgruppe.PGID)
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Löschen der Profilgruppe (DB): {e}\nMAID: {intMaid}")
        return jsonify(success=False, error="Fehler beim Löschen der Profilgruppe aus der Datenbank"), 400

    # 2. Dateien und S3 aufräumen
    strProfilgruppenUploadOrdner = os.path.join(current_app.config["UPLOAD_FOLDER"], strProfilgruppenOrdner)
    try:
        if os.path.exists(strProfilgruppenUploadOrdner):
            shutil.rmtree(strProfilgruppenUploadOrdner)

        s3_connection = get_s3_connection()
        cleaned_bucketname = get_profile_bucket_name(strProfilgruppenOrdner)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        new_bucket_name = f"{cleaned_bucketname}-deleted-{timestamp}"
        s3_connection.rename_bucket(str_original_bucket_name=cleaned_bucketname, str_new_bucket_name=new_bucket_name)
    except Exception as e:
        log.error(f"Exception beim Löschen des Gruppenordners. Error: {e}")

    log.info(f"Profilgruppe '{profilgruppenname}' von {intMaid} gelöscht")
    return jsonify(success=True, message="Profilgruppe gelöscht!"), 200


@admin_bp.route("/editProfilgruppenName", methods=["POST"])
@login_required
def editProfilgruppenName():
    data = request.get_json()
    alterName = unquote(data.get("alterName"))
    neuerName = unquote(data.get("neuerName"))
    intMaid = session["maid"]

    # SECURITY FIX
    if not istAdminoderhatZugriffAufProfilgruppe(alterName):
        log.warning(f"MAID {intMaid} versuchte unautorisiert '{alterName}' umzubenennen.")
        return jsonify(success=False, error="Keine Berechtigung, diese Profilgruppe umzubenennen."), 403

    if not neuerName or len(neuerName) < 4:
        return jsonify(success=False, error="Profilgruppenname zu kurz (mind. 4 Zeichen)"), 400

    if alterName == neuerName:
        return jsonify(success=True, message="Es wurden keine Änderungen durchgeführt."), 200

    if profile_service.get_profile_group_by_name(neuerName):
        return jsonify(success=False, error=f"Eine Profilgruppe mit dem Namen '{neuerName}' existiert bereits."), 400

    # Aufruf des neuen Service!
    success, msg, status_code = profile_service.rename_profile_group(alterName, neuerName)

    if success:
        log.info(f"Profilgruppe '{alterName}' erfolgreich umbenannt zu '{neuerName}' durch MAID: {intMaid}")
        return jsonify(success=True, message=msg), status_code
    else:
        return jsonify(success=False, error=msg), status_code

@admin_bp.route("/addProfilgruppe", methods=["POST"])
@login_required
def addProfilgruppe():
    data = request.get_json()
    profilgruppenname = data.get("profilgruppe")
    intMaid = session["maid"]

    if not profilgruppenname or len(profilgruppenname) < 4:
        return jsonify(success=False, error="Profilgruppenname zu kurz/fehlt"), 400

    if profile_service.get_profile_group_by_name(profilgruppenname):
        return jsonify(success=False, error=f"Profilgruppe '{profilgruppenname}' existiert bereits."), 400

    profilgruppenOrdner = secure_filename(profilgruppenname)
    if not profilgruppenOrdner:
        return jsonify(success=False, error="Profilgruppenname nicht akzeptiert"), 400

    # Ordner anlegen & DB Eintrag machen
    os.makedirs(os.path.join(current_app.config["UPLOAD_FOLDER"], profilgruppenOrdner), exist_ok=True)

    try:
        profile_service.create_profile_group(profilgruppenname, profilgruppenOrdner, intMaid)
        log.info(f"Profilgruppe '{profilgruppenname}' erfolgreich hinzugefügt, MAID: {intMaid}")
        return jsonify(success=True, message=f"Profilgruppe '{profilgruppenname}' hinzugefügt."), 201
    except Exception as e:
        db.session.rollback()
        log.error(f"Exception: {e}\n{traceback.format_exc()}, MAID: {intMaid}")
        return jsonify(success=False, error=f"Ein Fehler ist aufgetreten: {e}"), 500



@admin_bp.route("/getPgid", methods=["GET"])
@login_required
@check_profile_access
def getPgid():
    profilgruppe = profile_service.get_profile_group_by_name(g.profilgruppe)
    if not profilgruppe:
        log.warning(f"PGID nicht gefunden (MAID: {session['maid']}, Profilgruppenname: {g.profilgruppe})")
        return jsonify(success=False, error="PGID konnte nicht gefunden werden.")
    return jsonify(success=True, message=profilgruppe.PGID)


@admin_bp.route("/push", methods=["POST"])
@login_required
@check_profile_access
def push():
    """
    Verarbeitet das Hochladen von Dateien zum Server und S3.
    """
    intMaid = session["maid"]
    file = request.files.get("file")
    angegebener_dateityp = request.form.get("dateityp")
    files = request.files.getlist("files[]")

    if not file and not files:
        return jsonify(success=False, error="Keine Datei hochgeladen"), 400
    if not angegebener_dateityp:
        return jsonify(success=False, error="Kein Dateityp angegeben"), 400

    profilgruppe = profile_service.get_profile_group_by_name(g.profilgruppe)
    if not profilgruppe or not profilgruppe.gruppenordner:
        return jsonify(success=False, error="Profilgruppenordner nicht gefunden"), 400

    profilgruppenOrdner = os.path.join(current_app.config["UPLOAD_FOLDER"], profilgruppe.gruppenordner)

    try:
        # Fall 1: HTML Ordner-Upload
        if angegebener_dateityp == "html":
            ordnerName = request.form.get("ordnerName")
            success, error_msg, folder_path, PathHtmlDatei = handle_folder_upload(
                intMaid, profilgruppe.PGID, profilgruppenOrdner, ordnerName, files
            )
            if not success:
                return jsonify(success=False, error=error_msg), 400
            return jsonify(success=True, message="Ordner hochgeladen", newFilePath=os.path.basename(PathHtmlDatei))

        # Fall 2: Einzeldatei-Upload (Bild, Video, PDF)
        if file is not None and file.filename == "":
            return jsonify(success=False, error="Keine Datei ausgewählt"), 400

        success, result_or_error, videolaenge = handle_single_file_upload(
            file_obj=file,
            angegebener_dateityp=angegebener_dateityp,
            gruppenordner=profilgruppe.gruppenordner,
            abs_gruppen_ordner=profilgruppenOrdner
        )

        if not success:
            return jsonify(success=False, error=result_or_error), 400

        return jsonify(success=True, message="Upload erfolgreich", newFilePath=result_or_error, videolaenge=videolaenge)

    except Exception as e:
        log.error(f"Kritischer Fehler in der Push-Route: {e}\n{traceback.format_exc()}")
        return jsonify(success=False, error="Interner Serverfehler beim Upload"), 500
