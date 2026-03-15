import logging
from sqlalchemy import or_
from backend import db
from werkzeug.utils import secure_filename
from backend.db.models import (
    Profilgruppe, ProfilInhalt, Profilgruppenrechte,
    ClientgruppeZuProfilgruppe, Clientgruppen
)
import os
import traceback
from flask import current_app
from backend.services.profiles.validation import validate_profile_element
from backend.services.profiles.files import bereinige_datei_und_s3, delete_removed_profile_paths
from backend.integrations.storage.s3 import get_profile_bucket_name, get_s3_connection
from backend.core.config import Config

config: Config = Config()
log: logging.Logger = config.get_logger()


def rename_profile_group(alterName: str, neuerName: str) -> tuple[bool, str, int]:
    """
    Benennt eine Profilgruppe lokal, im S3 und in der Datenbank um.
    Gibt ein Tuple zurück: (Erfolg: bool, Meldung: str, HTTP-Statuscode: int)
    """
    alte_gruppe = get_profile_group_by_name(alterName)
    if not alte_gruppe:
        return False, "Alte Profilgruppe nicht gefunden.", 404

    neuerprofilgruppenOrdner = secure_filename(neuerName)
    alter_ordner = os.path.join(current_app.config["UPLOAD_FOLDER"], alte_gruppe.gruppenordner)
    neuer_ordner = os.path.join(current_app.config["UPLOAD_FOLDER"], neuerprofilgruppenOrdner)

    # 1. Ordner und S3 umbenennen
    try:
        s3_connection = get_s3_connection()
        cleaned_bucketname_old = get_profile_bucket_name(alte_gruppe.gruppenordner)
        new_bucket_name = get_profile_bucket_name(neuerprofilgruppenOrdner)

        if not os.path.exists(alter_ordner):
            log.info(
                f"Alter Ordner '{alter_ordner}' lokal nicht vorhanden. Lade aus S3-Bucket '{cleaned_bucketname_old}' herunter.")
            os.makedirs(alter_ordner, exist_ok=True)
            s3_connection.download_bucket(str_bucket_name=cleaned_bucketname_old, local_path=alter_ordner)

        os.rename(alter_ordner, neuer_ordner)
        log.info(f"Lokaler Ordner von '{alter_ordner}' nach '{neuer_ordner}' umbenannt.")

        s3_connection.rename_bucket(str_original_bucket_name=cleaned_bucketname_old,
                                    str_new_bucket_name=new_bucket_name)
        log.info(f"S3-Bucket von '{cleaned_bucketname_old}' nach '{new_bucket_name}' umbenannt.")
    except Exception as e:
        log.error(f"Fehler beim Umbenennen des Ordners (S3/Lokal) von '{alterName}' zu '{neuerName}': {e}",
                  exc_info=True)
        return False, f"Fehler beim Umbenennen des Ordners: {e}", 500

    # 2. Datenbank aktualisieren
    try:
        update_profile_group_name(alte_gruppe, neuerName, neuerprofilgruppenOrdner)
        log.info(f"Profilgruppe '{alterName}' erfolgreich in der DB zu '{neuerName}' umbenannt.")
        return True, f"Profilgruppenname erfolgreich zu '{neuerName}' geändert.", 200
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler bei DB-Umbenennung von '{alterName}' zu '{neuerName}': {e}", exc_info=True)
        return False, f"Ein interner Datenbankfehler ist aufgetreten.", 500


def get_profiles_for_user(maid: int, is_admin: int) -> list:
    """Holt alle Profilgruppennamen für einen Benutzer aus der DB."""
    if is_admin == 1:
        query = Profilgruppe.query.with_entities(Profilgruppe.profilgruppenname).order_by(Profilgruppe.PGID).all()
    else:
        query = db.session.query(Profilgruppe.profilgruppenname).outerjoin(
            Profilgruppenrechte, Profilgruppenrechte.PGID == Profilgruppe.PGID
        ).filter(
            or_(
                Profilgruppe.inhaberMAID == maid,
                Profilgruppenrechte.MAID == maid
            )
        ).order_by(Profilgruppe.PGID).distinct().all()

    return [name[0] for name in query]


def get_profile_group_by_name(name: str):
    """Sucht ein Profilgruppen-Objekt anhand des Namens."""
    return Profilgruppe.query.filter_by(profilgruppenname=name).first()


def get_clientgruppe_by_cgid(cgid: int):
    """Sucht eine Clientgruppe anhand der ID."""
    return Clientgruppen.query.filter_by(CGID=cgid).first()


def create_profile_group(name: str, folder: str, maid: int):
    """Legt eine neue Profilgruppe in der DB an."""
    try:
        neue_gruppe = Profilgruppe(
            profilgruppenname=name,
            inhaberMAID=maid,
            gruppenordner=folder,
            bearbZeit=db.func.current_timestamp()
        )
        db.session.add(neue_gruppe)
        db.session.commit()
        log.info(f"Profilgruppe '{name}' (Ordner: {folder}) erfolgreich von MAID {maid} erstellt.")
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Erstellen der Profilgruppe '{name}': {e}", exc_info=True)
        raise


def delete_profile_group_db_data(pgid: int):
    """Löscht eine Profilgruppe und alle verknüpften DB-Einträge."""
    try:
        ProfilInhalt.query.filter_by(PGID=pgid).delete()
        ClientgruppeZuProfilgruppe.query.filter_by(PGID=pgid).delete()
        Profilgruppenrechte.query.filter_by(PGID=pgid).delete()
        Profilgruppe.query.filter_by(PGID=pgid).delete()
        db.session.commit()
        log.info(f"Profilgruppe mit PGID {pgid} und alle zugehörigen Daten erfolgreich gelöscht.")
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Löschen der Profilgruppe (PGID: {pgid}): {e}", exc_info=True)
        raise


def update_profile_group_name(group_obj: Profilgruppe, new_name: str, new_folder: str):
    """Aktualisiert Namen und Ordner einer Profilgruppe in der DB."""
    group_obj.profilgruppenname = new_name
    group_obj.gruppenordner = new_folder
    db.session.commit()


def toggle_clientgroup_assignment(cgid: int, pgid: int, maid: int, zugeordnet: bool):
    """Fügt eine Stationsgruppen-Zuordnung hinzu oder löscht sie."""
    try:
        if zugeordnet:
            existiert = db.session.query(ClientgruppeZuProfilgruppe.ZUORDID).filter_by(CGID=cgid, PGID=pgid).scalar()
            if not existiert:
                neue_zuordnung = ClientgruppeZuProfilgruppe(
                    CGID=cgid, PGID=pgid, bearbMAID=maid, bearbZeit=db.func.current_timestamp()
                )
                db.session.add(neue_zuordnung)
                log.info(f"Zuordnung: Clientgruppe {cgid} zu Profilgruppe {pgid} durch MAID {maid} hinzugefügt.")
        else:
            ClientgruppeZuProfilgruppe.query.filter_by(CGID=cgid, PGID=pgid).delete()
            log.info(f"Zuordnung: Clientgruppe {cgid} von Profilgruppe {pgid} durch MAID {maid} entfernt.")

        db.session.commit()
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Ändern der Zuordnung (CGID: {cgid}, PGID: {pgid}): {e}", exc_info=True)
        raise


def get_profile_details_data(profilgruppenname: str) -> dict:
    """
    Sammelt alle Profilplan-Details und Clientgruppen-Zuordnungen für eine Profilgruppe.
    """
    from backend.api.admin.utils import istAdminoderhatZugriffaufStationsgruppe

    # PGID der aktuellen Profilgruppe finden
    profilgruppe_id = db.session.query(Profilgruppe.PGID).filter_by(profilgruppenname=profilgruppenname).scalar()

    if not profilgruppe_id:
        return {"details": [], "clientgruppen": []}

    # 1. Details zu Profilplänen abrufen
    details_query = db.session.query(
        ProfilInhalt.pfad,
        ProfilInhalt.dateityp,
        ProfilInhalt.dauer_sekunden,
        ProfilInhalt.auto_scroll,
        ProfilInhalt.aktiv,
        ProfilInhalt.aktuellerStand
    ).filter(
        ProfilInhalt.PGID == profilgruppe_id
    ).order_by(
        ProfilInhalt.nummer_reihenfolge
    ).all()

    # Umwandlung in eine Liste von Dictionaries (Aktueller Stand-Daten werden ignoriert)
    details_list = [{
        "pfad": detail.pfad,
        "dateityp": detail.dateityp,
        "dauer_sekunden": detail.dauer_sekunden,
        "auto_scroll": "Ja" if detail.auto_scroll else "Nein",
        "aktiv": 1 if detail.aktiv else 0
    } for detail in details_query if detail.aktuellerStand == 0]

    # 2. Clientgruppen und Zuordnungen abrufen
    clientgruppen = db.session.query(
        Clientgruppen.CGID,
        Clientgruppen.clientgruppenname
    ).distinct().all()

    zuordnungen_query = db.session.query(ClientgruppeZuProfilgruppe.CGID).filter(
        ClientgruppeZuProfilgruppe.PGID == profilgruppe_id
    ).all()
    zuordnungen_set = {zuordnung.CGID for zuordnung in zuordnungen_query}

    # Liste bauen inkl. Berechtigungs-Check für den aktuellen User
    clientgruppen_list = [{
        "CGID": clientgruppe.CGID,
        "clientgruppenname": clientgruppe.clientgruppenname,
        "zugeordnet": clientgruppe.CGID in zuordnungen_set,
        "freigegeben": istAdminoderhatZugriffaufStationsgruppe(clientgruppe.clientgruppenname)
    } for clientgruppe in clientgruppen]

    return {
        "details": details_list,
        "clientgruppen": clientgruppen_list
    }


def save_profile_details(profilgruppenname: str, data: list, maid: int, already_pushed: bool) -> tuple[bool, str]:
    """
    Business-Logik für das Speichern der Profilelemente.
    Gibt (Success: bool, Message: str) zurück.
    """
    profilgruppe = get_profile_group_by_name(profilgruppenname)
    if not profilgruppe:
        return False, f"Profilgruppe '{profilgruppenname}' nicht gefunden"

    strProfilgruppenOrdner = profilgruppe.gruppenordner
    if not strProfilgruppenOrdner:
        return False, "Profilgruppenordner nicht gefunden"

    abs_gruppen_ordner = os.path.join(current_app.config["UPLOAD_FOLDER"], strProfilgruppenOrdner)
    lst_reihenfolge = [element["url"] for element in data]

    aktuelle_eintraege = ProfilInhalt.query.filter_by(PGID=profilgruppe.PGID, aktuellerStand=0).all()
    aktuelle_pfade = {eintrag.pfad: eintrag for eintrag in aktuelle_eintraege}
    neue_daten = {item["url"]: item for item in data}

    aktuelle_pfad_set = {inhalt.pfad for inhalt in aktuelle_eintraege if inhalt.dateityp != "url"}
    neue_pfad_set = {inhalt["url"] for inhalt in data if inhalt["dateityp"] != "url"}

    # 1. Lokale Dateien löschen, die aus dem UI entfernt wurden
    zu_loeschen_pfade = aktuelle_pfad_set - neue_pfad_set
    # delete_removed_profile_paths(abs_gruppen_ordner, zu_loeschen_pfade)

    lst_added_files = []
    booSpeicherFehler = False
    return_message = "Profilinhalte erfolgreich gespeichert."

    try:
        # 2. DB Einträge löschen
        zu_loeschen_db = set(aktuelle_pfade) - set(neue_daten)
        for pfad in zu_loeschen_db:
            db.session.delete(aktuelle_pfade[pfad])

        # 3. Neue Einträge anlegen
        zu_erstellen = set(neue_daten) - set(aktuelle_pfade)
        for pfad in zu_erstellen:
            if pfad == "":
                lst_reihenfolge.remove(pfad)
                continue

            if pfad not in lst_added_files:
                lst_added_files.append(pfad)

            neue_eintrag_daten = neue_daten[pfad]
            is_valid, error_msg = validate_profile_element(neue_eintrag_daten, maid)

            if not is_valid:
                lst_reihenfolge.remove(pfad)
                if already_pushed:
                    bereinige_datei_und_s3(pfad, abs_gruppen_ordner, profilgruppe.gruppenordner)

                booSpeicherFehler = True
                return_message = (
                    return_message + f"\nFehler bei '{pfad}': {error_msg}") if return_message != "Profilinhalte erfolgreich gespeichert." else f"Fehler bei '{pfad}': {error_msg}"
                continue

            # Fehlende Dateien ggf. aus S3 nachladen
            if neue_eintrag_daten["dateityp"] in ["bild", "video", "html", "pdf"]:
                speicherPfad = os.path.join(abs_gruppen_ordner, pfad)
                if not os.path.exists(speicherPfad):
                    s3_connection = get_s3_connection()
                    cleaned_bucketname = get_profile_bucket_name(profilgruppe.gruppenordner)
                    try:
                        s3_connection.download_directory(str_bucket_name=cleaned_bucketname, dir_path=pfad)
                    except Exception:
                        lst_reihenfolge.remove(pfad)
                        booSpeicherFehler = True
                        return_message = (
                            return_message + f"\nFehler bei '{pfad}': Datei nicht in S3") if return_message != "Profilinhalte erfolgreich gespeichert." else f"Fehler bei '{pfad}': Datei nicht in S3"
                        continue

            neuer_eintrag = ProfilInhalt(
                PGID=profilgruppe.PGID,
                dateityp=neue_eintrag_daten["dateityp"],
                pfad=pfad,
                dauer_sekunden=neue_eintrag_daten.get("dauer_sekunden", 0),
                auto_scroll=neue_eintrag_daten.get("scrollen", 0),
                nummer_reihenfolge=neue_eintrag_daten.get("nummer_reihenfolge", 0),
                aktiv=1 if int(neue_eintrag_daten.get("aktiv", 1)) else 0,
                bearbMAID=maid,
                bearbZeit=db.func.current_timestamp(),
                aktuellerStand=0
            )
            db.session.add(neuer_eintrag)

        # 4. Bestehende Einträge aktualisieren
        zu_aktualisieren = set(neue_daten.keys()) & set(aktuelle_pfade.keys())
        for pfad in zu_aktualisieren:
            aktueller_eintrag = aktuelle_pfade[pfad]
            neuer_eintrag_daten = neue_daten[pfad]
            is_valid, error_msg = validate_profile_element(neuer_eintrag_daten, maid)

            if not is_valid:
                booSpeicherFehler = True
                return_message = (
                    return_message + f"\nFehler bei '{pfad}': {error_msg}"
                ) if return_message != "Profilinhalte erfolgreich gespeichert." else f"Fehler bei '{pfad}': {error_msg}"
                continue

            if aktueller_eintrag.dateityp != neuer_eintrag_daten["dateityp"]:
                booSpeicherFehler = True
                return_message = (
                        return_message + f"\nFehler bei '{pfad}': Dateityp ändern nicht erlaubt") if return_message != "Profilinhalte erfolgreich gespeichert." else f"Fehler bei '{pfad}': Dateityp ändern nicht erlaubt"
                continue

            aktueller_eintrag.dauer_sekunden = neuer_eintrag_daten.get("dauer_sekunden",
                                                                       aktueller_eintrag.dauer_sekunden)
            aktueller_eintrag.auto_scroll = neuer_eintrag_daten.get("scrollen", aktueller_eintrag.auto_scroll)
            aktueller_eintrag.aktiv = 1 if int(neuer_eintrag_daten.get("aktiv", 1)) else 0

        # 5. Reihenfolge setzen
        i = 1
        for url in lst_reihenfolge:
            eintrag = ProfilInhalt.query.filter_by(PGID=profilgruppe.PGID, pfad=url).first()
            if eintrag and eintrag.nummer_reihenfolge != i:
                eintrag.nummer_reihenfolge = 0 if eintrag.aktuellerStand == 1 else i
                db.session.add(eintrag)
            i += 1
        # ERST Commit machen!
        db.session.commit()
        log.info(f"Profilinhalte für '{profilgruppenname}' erfolgreich gespeichert (MAID: {maid}).")

        # WENN der Commit geklappt hat, räumen wir die Festplatte auf!
        if zu_loeschen_pfade:
            delete_removed_profile_paths(abs_gruppen_ordner, zu_loeschen_pfade)

        return not booSpeicherFehler, return_message

    except Exception as error:
        # Transaktions- und Dateisystem-Rollback gekapselt im Service!
        db.session.rollback()
        for added_file_pfad in lst_added_files:
            bereinige_datei_und_s3(added_file_pfad, abs_gruppen_ordner, profilgruppe.gruppenordner)
        log.error(f"Fehler in save_profile_details für '{profilgruppenname}': {error}", exc_info=True)
        return False, f"Interner Fehler: {error}"
