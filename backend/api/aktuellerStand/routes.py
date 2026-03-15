#!/usr/bin/python3
import logging
import os
import sys
from flask import request, jsonify, Blueprint, current_app
from backend.db.models import ProfilInhalt, Profilgruppe
from backend import db
from backend.integrations.storage.s3 import S3Connection
from backend.core.config import Config

aktueller_stand_bp = Blueprint("aktueller_stand", __name__)



config = Config()
log: logging.Logger = config.get_logger()


@aktueller_stand_bp.route("/saveMedia", methods=["POST"])
def saveMedia():
    # TODO: Authentifizierung
    try:
        request_data = request.form
        # profilname = request_data.get("profilname")
        str_typ = request_data.get("str_typ")
        str_dauer = request_data.get("str_dauer")
        pgid = request_data.get("pgid")
        file = request.files.get("file")


        # Überprüfen, ob eine Datei und die notwendigen Felder vorhanden sind
        if not str_typ or not str_dauer or not file or not pgid:
            return jsonify(success=False, error="Fehlende erforderliche Daten"), 400
        pgid = "93"  # TODO: weg

        profilgruppe = db.session.query(
            Profilgruppe.profilgruppenname,
            Profilgruppe.gruppenordner
        ).filter(
            Profilgruppe.PGID == pgid
        ).first()

        profilgruppenname = profilgruppe.profilgruppenname
        profilgruppenOrdner = profilgruppe.gruppenordner
        if not profilgruppenOrdner or len(profilgruppenOrdner) == 0:
            log.warning(f"Profilgruppenordner nicht gefunden in aktuellerStand")
            return jsonify(success=False, error="Profilgruppenordner nicht gefunden"), 400

        save_directory = os.path.join(current_app.config["UPLOAD_FOLDER"], profilgruppenOrdner)

        log.debug(f"file.filename: {file.filename} save_directory: {save_directory}")
        if not os.path.exists(save_directory):
            log.warning(f"Ordner {save_directory} (save_directory={save_directory}) existiert nicht, lege ihn an.")
            os.makedirs(save_directory)

        file_save_path = os.path.join(save_directory, file.filename)

        log.debug(f"file_save_path: {file_save_path}")
        file.save(file_save_path)
        log.debug(f"Upload zu S3...")
        s3_access_key = current_app.config["STR_S3_ACCESS_KEY"]
        s3_secret_key = current_app.config["STR_S3_SECRET_KEY"]
        s3_connection = S3Connection(str_access_key=s3_access_key, str_token=s3_secret_key,
                                     boo_reraise_exceptions=True, boo_test=current_app.config["TEST"])

        cleaned_bucketname = s3_connection.clean_bucketname(f"media-{profilgruppenname}")
        boo_existing_file_deleted = s3_connection.delete_file(str_object_name=file.filename,
                                                              str_bucket_name=cleaned_bucketname)
        if boo_existing_file_deleted:
            log.debug(f"Datei {file.filename} existierte bereits in {cleaned_bucketname}, entfernt...")

        s3_connection.upload_file(str_filepath=file_save_path,
                                  str_bucket_name=cleaned_bucketname,
                                  str_object_name=file.filename)
        log.debug(f"Upload von {file.filename} in {cleaned_bucketname} erfolgreich.")

        log.debug(f"AktuellerStand fügt {file.filename} zu Profilgruppe {profilgruppenname} mit Dauer {str_dauer} in DB hinzu")
        eintrag_vorhanden = ProfilInhalt.query.filter_by(pfad=file.filename, PGID=int(pgid), aktuellerStand=1).first()
        if eintrag_vorhanden is not None:
            log.debug("Eintrag bereits vorhanden")
            return jsonify(success=True), 200
        neuer_eintrag = ProfilInhalt(
            PGID=int(pgid),
            dateityp=str_typ.lower(),
            pfad=file.filename,
            dauer_sekunden=int(str_dauer),
            nummer_reihenfolge=0,
            aktiv=1,
            bearbMAID=0,
            bearbZeit=db.func.current_timestamp(),
            aktuellerStand=1
        )
        db.session.add(neuer_eintrag)
        db.session.commit()
        log.debug("Eintrag gespeichert")

        return jsonify(success=True), 200
    except Exception as e:
        db.session.rollback()
        exc_type, exc_obj, exc_tb = sys.exc_info()
        log.error(f"Fehler in saveMedia: {e}, Zeile: {exc_tb.tb_lineno}")
        return jsonify(success=False, error=f"Fehler bei Upload: {e}"), 500
