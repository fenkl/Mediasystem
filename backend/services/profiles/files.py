import os
import shutil
import traceback
import logging
from werkzeug.utils import secure_filename
from flask import current_app
from backend.core.config import Config
from backend.integrations.media import file_checker
from backend.integrations.storage.s3 import get_s3_connection, get_profile_bucket_name
from pathlib import Path

config = Config()
log: logging.Logger = config.get_logger()

def cleanup_path(path):
    """Sicheres Löschen einer Datei oder eines Ordners."""
    if path and os.path.exists(path):
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            log.info(f"Cleanup: '{path}' erfolgreich gelöscht.")
        except Exception as e:
            log.error(f"Fehler beim Cleanup von '{path}': {e}", exc_info=True)

def get_directory_size(path: str) -> int:
    """Berechnet die echte Gesamtgröße eines Ordners inklusive aller Unterordner und Dateien."""
    total = 0
    for root, _, files in os.walk(path):
        for name in files:
            file_path = os.path.join(root, name)
            if os.path.isfile(file_path):
                total += os.path.getsize(file_path)
    return total


def delete_removed_profile_paths(strProfilgruppenOrdner: str, paths_to_delete: set):
    """
    Löscht abgewählte HTML-Ordner und PDF-Artefakte von der lokalen Festplatte.
    """
    for pfad in paths_to_delete:
        ordner_entfernen = None
        datei_entfernen = os.path.join(strProfilgruppenOrdner, pfad)

        if ".html" in pfad:
            basis_name = pfad.rsplit(".", 1)[0].lower()
            for ordner in Path(strProfilgruppenOrdner).iterdir():
                if ordner.is_dir() and ordner.name.lower().startswith(basis_name):
                    ordner_entfernen = ordner
                    break

        if "pdf" in os.path.basename(datei_entfernen):
            ordner_entfernen = datei_entfernen
            datei_entfernen = None

        try:
            if ordner_entfernen is not None:
                shutil.rmtree(ordner_entfernen)
                log.info(f"Ordner {ordner_entfernen} entfernt.")
            elif datei_entfernen is not None:
                os.remove(datei_entfernen)
                log.info(f"Datei {datei_entfernen} gelöscht.")
        except Exception as e:
            log.error(f"Fehler beim Entfernen von '{datei_entfernen}' oder '{ordner_entfernen}': {e}", exc_info=True)

def bereinige_datei_und_s3(pfad, strProfilgruppenOrdner, gruppenordner):
    """
    Hilfsfunktion zum Löschen verwaister Dateien/Ordner nach fehlgeschlagenem Push/Save.
    Löscht lokal und im S3-Bucket.
    """
    ziel_pfad = os.path.join(strProfilgruppenOrdner, pfad)

    # Lokal löschen
    try:
        if os.path.exists(ziel_pfad):
            if os.path.isdir(ziel_pfad):
                shutil.rmtree(ziel_pfad)
            else:
                os.remove(ziel_pfad)
            log.info(f"Bereinigung: {ziel_pfad} lokal gelöscht.")
    except Exception as e:
        log.error(f"Bereinigung: Fehler beim lokalen Löschen von '{ziel_pfad}': {e}", exc_info=True)

    # Aus S3 löschen
    try:
        s3_connection = get_s3_connection()
        cleaned_bucketname = get_profile_bucket_name(gruppenordner=gruppenordner)
        if hasattr(s3_connection, 'delete_file'):
            s3_connection.delete_file(str_bucket_name=cleaned_bucketname, str_object_name=pfad)
            log.info(f"Bereinigung: '{pfad}' aus S3-Bucket '{cleaned_bucketname}' gelöscht.")
    except Exception as e:
        log.error(f"Bereinigung: Fehler beim Löschen aus S3 ('{pfad}'): {e}", exc_info=True)


def handle_single_file_upload(file_obj, angegebener_dateityp, gruppenordner, abs_gruppen_ordner):
    """
    Speichert, validiert und verarbeitet eine hochgeladene Einzeldatei.
    Lädt sie anschließend ins S3 hoch.
    Gibt zurück: (Erfolg: bool, Dateiname_oder_Fehlermeldung: str, Videolaenge: int)
    """
    save_path = None
    new_save_path = None
    videolaenge = 0

    try:
        filename = secure_filename(file_obj.filename)
        if not filename:
            log.warning("File-Upload abgebrochen: Dateiname nicht akzeptiert.")
            return False, "Dateiname nicht akzeptiert", 0

        save_path = os.path.join(abs_gruppen_ordner, filename)
        if os.path.exists(save_path):
            log.warning(f"File-Upload abgebrochen: Datei '{filename}' existiert bereits in '{abs_gruppen_ordner}'.")
            return False, "Datei existiert bereits.", 0

        os.makedirs(abs_gruppen_ordner, exist_ok=True)
        file_obj.save(save_path)
        log.info(f"Datei '{filename}' temporär gespeichert unter '{save_path}'.")

        if os.path.getsize(save_path) > current_app.config["MAX_FILE_SIZE"]:
            log.warning(f"File-Upload abgebrochen: Datei '{filename}' zu groß ({os.path.getsize(save_path)} Bytes).")
            cleanup_path(path=save_path)
            return False, "Dateigröße ueberschreitet Limit", 0

        try:
            erkanntes_dateiformat = file_checker.pruefeDateityp(pfad=save_path)
        except IsADirectoryError:
            cleanup_path(path=save_path)
            return False, "Ordner-Upload hier nicht erlaubt.", 0

        erlaubte_formate = current_app.config["DICERLAUBTEDATEIFORMATE"]
        if not any(erkanntes_dateiformat in formate for formate in
                   erlaubte_formate.values()) or erkanntes_dateiformat not in erlaubte_formate.get(angegebener_dateityp,
                                                                                                   []):
            cleanup_path(path=save_path)
            return False, f"Dateityp '{erkanntes_dateiformat}' nicht erlaubt/passend.", 0

        if file_checker.dateigroesseIstNull(pfad=save_path):
            cleanup_path(path=save_path)
            return False, "Datei ist leer", 0

        # Datei mit korrekter Endung umbenennen
        new_save_path = file_checker.DateiendungAnhaengen(save_path, erkanntes_dateiformat)
        if os.path.exists(new_save_path) and new_save_path != save_path:
            cleanup_path(path=save_path)
            return False, "Datei mit dieser Endung existiert bereits.", 0

        os.rename(save_path, new_save_path)

        # PDF Konvertierung
        if erkanntes_dateiformat == "pdf":
            from backend.integrations.media import converter
            base_no_ext = os.path.splitext(new_save_path)[0]
            if not converter.konvertiere_pdf_zu_png(pdf_path=new_save_path, output_folder=base_no_ext):
                cleanup_path(path=base_no_ext)
                cleanup_path(path=new_save_path)
                return False, "PDF-Konvertierung fehlgeschlagen", 0
            new_save_path = f"{base_no_ext}_pdf_to_png"

        final_filename = os.path.basename(new_save_path)

        # Videolänge ermitteln
        if erkanntes_dateiformat in erlaubte_formate.get("video", []):
            try:
                videolaenge = int(file_checker.videolaenge(new_save_path))
            except Exception:
                os.remove(new_save_path)
                return False, "Fehlerhafte Videodatei", 0

        # S3 Upload
        cleaned_bucketname = get_profile_bucket_name(gruppenordner)
        s3_connection = get_s3_connection()

        if os.path.isdir(new_save_path):
            s3_connection.upload_directory(dir_path=new_save_path, str_bucket_name=cleaned_bucketname)
            log.info(f"Verzeichnis '{new_save_path}' erfolgreich in S3-Bucket '{cleaned_bucketname}' hochgeladen.")
        else:
            s3_connection.upload_file(str_filepath=new_save_path, str_bucket_name=cleaned_bucketname,
                                      str_object_name=final_filename)
            log.info(f"Datei '{final_filename}' erfolgreich in S3-Bucket '{cleaned_bucketname}' hochgeladen.")

        return True, final_filename, videolaenge

    except Exception as error:
        cleanup_path(path=save_path)
        cleanup_path(path=new_save_path)
        log.error(f"Fehler in handle_single_file_upload: {error}\n{traceback.format_exc()}", exc_info=True)
        return False, "Interner Fehler beim Verarbeiten der Datei", 0


def handle_folder_upload(intMaid, pgid, profilgruppenOrdner, ordnerName, files):
    """
    Verarbeitet das Hochladen eines Ordners für eine spezifische Profilgruppe.
    """
    if not ordnerName:
        log.warning(f"MAID {intMaid}, Fehler bei Ordnernamenübergabe")
        return False, "Fehler bei Ordnernameübergabe", None, None

    folder_name = secure_filename(ordnerName)
    if not folder_name:
        log.warning(f"Ordnername wurde nicht akzeptiert ({ordnerName}), MAID: {intMaid}")
        return False, "Ordnername nicht akzeptiert", None, None

    folder_path = os.path.join(profilgruppenOrdner, folder_name)

    if os.path.exists(folder_path):
        log.warning(f"Ordner '{folder_name}' existiert bereits, MAID: {intMaid}")
        return False, "Ordner existiert bereits", None, None

    os.makedirs(folder_path)

    for file in files:
        filename = secure_filename(os.path.basename(file.filename))
        file_path = os.path.join(folder_path, filename)
        file.save(file_path)
        log.info(f"Ordner-Upload: Datei '{filename}' gespeichert in '{folder_path}'.")

    file_size = get_directory_size(folder_path)

    if file_size > current_app.config["MAX_FILE_SIZE"]:
        cleanup_path(path=folder_path)
        log.warning(f"Ordner zu groß ({file_size} Bytes), MAID: {intMaid}")
        return False, "Ordnergröße ueberschreitet das Limit", None, None

    ordnerOk, htmlDateinameOk, PathHtmlDatei = file_checker.HtmlOrdnerOk(pfad=folder_path, booGibHtmlDatei=True)
    if not ordnerOk:
        cleanup_path(path=folder_path)
        log.warning(f"MAID: {intMaid}. Der angegebene Ordner {folder_path} enthält keine HTML-Datei, Abbruch.")
        return False, "Der angegebene Ordner enthält keine HTML-Datei, bitte füge diese in den Ordner ein.", None, None

    if not htmlDateinameOk:
        cleanup_path(path=folder_path)
        log.warning(f"MAID: {intMaid}. HTML-Dateiname {PathHtmlDatei} nicht akzeptiert, Ordnername ({folder_path})")
        return False, "Der HTML-Dateiname muss im Ordnernamen enthalten sein.", None, None

    new_html_Path = os.path.join(profilgruppenOrdner, os.path.basename(PathHtmlDatei))
    if os.path.exists(new_html_Path):
        cleanup_path(path=folder_path)
        log.warning(f"MAID: {intMaid}. Die HTML-Datei existiert bereits.")
        return False, "Die HTML-Datei existiert bereits.", None, None

    shutil.move(PathHtmlDatei, new_html_Path)

    try:
        file_checker.schreibeHtmlDateium(new_html_Path, pgid)
    except Exception as e:
        cleanup_path(folder_path)
        cleanup_path(new_html_Path)
        tb = traceback.format_exc()
        log.error(f"Fehler beim HTML-Datei umschreiben: {e}\n{tb}\nDateiname: {new_html_Path}\nMAID: {intMaid}", exc_info=True)
        return False, "Fehler beim Verarbeiten der HTML-Datei.", None, None

    return True, None, folder_path, new_html_Path

