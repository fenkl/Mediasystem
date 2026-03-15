import zipfile
import io
import os
import logging
import requests
from urllib.parse import urlencode

from flask import request, jsonify, send_from_directory, Blueprint, current_app, send_file, Response, redirect

from backend import db
from backend.core.config import Config
from backend.services import mediapc_service, proxy_service
from backend.integrations.storage.s3 import get_profile_bucket_name, get_s3_connection

config = Config()
log: logging.Logger = config.get_logger()

bp = Blueprint("mediapc", __name__)  # in der App-Factory unter /api/mediapc registriert

ERROR_PAGE_URL = "/mediapc/urlproxy_error"  # in nginx locations definiert


def _client_ip():
    xff = request.headers.get('X-Forwarded-For')
    # log.info(f"header X-Forwarded-For: {xff}, request.remote_addr: {request.remote_addr}")
    return xff.split(',')[0].strip() if xff else request.remote_addr


@bp.get("/")
def info():
    return jsonify(service="mediapc", endpoints=["/playlist/next", "/uploads"])


@bp.route("/playlist/next", methods=["POST"])
def playlist_next():
    try:
        ip = _client_ip()
    except Exception as e:
        log.error(f"Fehler beim Holen der IP-Adresse: {e}")
        return jsonify(error="ip_unavailable"), 500

    try:
        log.info(f"Remote IP: {ip}")
        data = request.get_json(force=True) if request.is_json else (request.json or {})
        current_url_index = int(data.get("current_url_index", 0) or 0)

        # 1. DB-Logik über den neuen Service abwickeln
        result = mediapc_service.get_playlist_data_for_ip(ip, current_url_index)

        if "error" in result:
            return jsonify(result), result["status"]

        # 2. PDF-Sonderlogik (S3-Download)
        intSeitenanzahl = 0
        if result["type"] == "pdf":
            strProfilgruppenOrdner = result.get("gruppenordner")
            if not strProfilgruppenOrdner:
                log.warning(f"Profilgruppenordner für PGID {result['pgid']} nicht gefunden: {ip}")
                return jsonify(error="group_folder_missing"), 500

            dateiPfad = os.path.join(current_app.config["UPLOAD_FOLDER"], strProfilgruppenOrdner, result["url"])
            if not os.path.exists(dateiPfad):
                log.info(f"Ordner {dateiPfad} fehlt lokal, lade per S3...")

                # NEU: Saubere S3-Anbindung ohne Boilerplate!
                s3 = get_s3_connection()
                bucket = get_profile_bucket_name(strProfilgruppenOrdner)
                s3.download_directory(str_bucket_name=bucket, dir_path=dateiPfad)
                log.info(f"Bucket {bucket} → {dateiPfad} geladen")

            if os.path.exists(dateiPfad):
                files_in_directory = os.listdir(dateiPfad)
                intSeitenanzahl = sum(1 for f in files_in_directory if f.startswith("page-") and f.endswith(".png"))

        response = {
            "url": result["url"],
            "duration": result["duration"],
            "type": result["type"],
            "auto_scroll": result["auto_scroll"],
            "current_url_index": result["current_url_index"],
            "pgid": result["pgid"],
            "seitenanzahl": intSeitenanzahl,
            "liveticker": result["liveticker"],
            "int_aktuellerStand": result["int_aktuellerStand"]
        }

        return jsonify(response), 200

    except Exception as e:
        log.error(f"Unerwarteter Fehler in playlist_next: {e}\n", exc_info=True)
        return jsonify(error="unexpected_error", message="Interner Fehler"), 500


@bp.get("/error")
def error():
    msg = request.args.get("fehlermeldung", "")
    return jsonify(error="client_error", message=msg or "Unbekannter Fehler"), 400


@bp.route("/health", methods=["GET", "HEAD"])
def health():
    return ("", 204)


@bp.get("/uploads")
def uploads():
    """Liefert Dateien aus dem Upload-Ordner aus."""
    ipaddress = _client_ip()
    filename = request.args.get("filename")
    pgid = request.args.get("pgid")
    boo_download = str(request.args.get("download", "false")).lower() == "true"

    if not filename:
        return jsonify(error="filename_required"), 400
    if not pgid:
        return jsonify(error="pgid_required"), 400

    # Quick DB Call für den Ordnernamen
    # TODO: Service!
    from backend.db.models import Profilgruppe
    row = db.session.query(Profilgruppe.gruppenordner).filter(Profilgruppe.PGID == pgid).first()
    strProfilgruppenOrdner = row[0] if row else None

    if not strProfilgruppenOrdner:
        log.warning(f"Profilgruppenordner für PGID {pgid} nicht gefunden: {ipaddress}")
        return jsonify(error="group_folder_missing"), 500

    base_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], strProfilgruppenOrdner)
    use_directory = os.path.join(base_dir, os.path.dirname(filename)) if os.path.dirname(filename) else base_dir
    use_file = os.path.basename(filename)

    if not os.path.exists(os.path.join(use_directory, use_file)):
        os.makedirs(use_directory, exist_ok=True)
        log.info(f"Datei {use_file} lokal nicht verfügbar, lade per S3...")

        # NEU: Saubere S3-Anbindung
        s3 = get_s3_connection()
        bucket = get_profile_bucket_name(strProfilgruppenOrdner)
        try:
            s3.download_file(
                str_save_path=os.path.join(use_directory, use_file),
                str_bucket_name=bucket,
                str_object_name=use_file,
                log_error=False
            )
        except Exception:
            try:
                s3.download_file(
                    str_save_path=os.path.join(use_directory, use_file),
                    str_bucket_name=bucket,
                    str_object_name=f"{os.path.basename(use_directory)}/{use_file}",
                    log_error=False
                )
            except Exception as e2:
                log.error(f"S3-Download fehlgeschlagen. Bucket: {bucket}, Datei: {use_file}")
                # Optional: Hier könnte noch der Ordnerdownload greifen, wenn nötig
                return jsonify(success=False, error="download_failed"), 500

    # Ordner als ZIP?
    full_path = os.path.join(use_directory, use_file)
    if boo_download and os.path.isdir(full_path):
        try:
            memory_file, attachment_filename = zip_folder(use_directory, use_file)
            return send_file(memory_file, download_name=attachment_filename, as_attachment=True)
        except Exception as e:
            log.warning(f"Fehler beim Erstellen des ZIP-Archivs: {e}")
            return jsonify(success=False, error="zip_failed"), 500

    response = send_from_directory(use_directory, use_file, max_age=0)
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response


@bp.get("/urlproxy")
def urlproxy():
    target = request.args.get("url", "")
    mode = request.args.get("mode", "asset")  # page | asset
    duration = request.args.get("d", type=int) or 0
    ip = _client_ip()

    def _error(status: int, title: str, detail: str):
        # assets: leerer Body reicht, damit Browser keine HTML-Fehlerseite als "Asset" cached
        if mode != "page":
            return Response(b"", status=status)

        qs = urlencode({
            "status": status,
            "title": title,
            "detail": detail,
            "url": target,
            "d": duration
        })
        log.info(f"Gebe 302 zurück: {ERROR_PAGE_URL}?{qs}")
        return redirect(f"{ERROR_PAGE_URL}?{qs}", code=302)

    def _status_title_detail(status_code: int, reason: str = ""):
        reason = (reason or "").strip()
        if status_code == 404:
            return "Inhalt nicht gefunden", f"Die Zielseite wurde nicht gefunden. {reason}".strip()
        if status_code in (401, 403):
            return "Zugriff nicht erlaubt", f"Der Zugriff auf die Zielseite wurde verweigert. {reason}".strip()
        if 400 <= status_code < 500:
            return "Ungültige Anfrage", f"Die Zielseite lieferte einen Client-Fehler ({status_code}). {reason}".strip()
        if status_code >= 500:
            return "Serverfehler", f"Die Zielseite lieferte einen Server-Fehler ({status_code}). {reason}".strip()
        return "Fehler", f"HTTP-Fehler ({status_code}). {reason}".strip()

    try:
        if not target:
            return _error(400, "URL fehlt", "Es wurde keine URL übergeben.")

        # Nutzung des ausgelagerten Service
        if not proxy_service.is_allowed(target):
            return _error(403, "URL nicht erlaubt", "Diese URL ist nicht freigegeben (Allowlist).")

        fwd_headers = {
            "User-Agent": request.headers.get("User-Agent", "Mozilla/5.0"),
            "Accept": request.headers.get("Accept", "*/*"),
        }

        r = requests.get(target, headers=fwd_headers, timeout=15, allow_redirects=True)

        if mode == "page" and r.status_code >= 400:
            title, detail = _status_title_detail(r.status_code, getattr(r, "reason", "") or "")
            return _error(r.status_code, title, detail)

        ct = (r.headers.get("Content-Type", "") or "").lower()
        hop = {"content-encoding", "content-length", "transfer-encoding", "connection"}
        headers = {k: v for k, v in r.headers.items() if k.lower() not in hop}
        body = r.content

        # JS Rewrite via Service
        if mode == "asset" and ("javascript" in ct or ct.endswith("/js")):
            try:
                js = proxy_service.strip_sourcemap_comments(r.text)
                body = js.encode(r.encoding or "utf-8")
                headers["Content-Type"] = "application/javascript; charset=utf-8"
            except Exception:
                pass

        # HTML Rewrite via Service
        if "text/html" in ct:
            html = proxy_service.rewrite_html(r.text, r.url)
            body = html.encode(r.encoding or "utf-8")
            headers["Content-Type"] = "text/html; charset=utf-8"
            headers.pop("Content-Security-Policy", None)
            headers.pop("Content-Security-Policy-Report-Only", None)

        # CSS Rewrite via Service
        elif "text/css" in ct:
            css = proxy_service.rewrite_css(r.text, r.url)
            body = css.encode(r.encoding or "utf-8")
            headers["Content-Type"] = "text/css; charset=utf-8"

        resp = Response(body, status=r.status_code, headers=headers)
        resp.headers["Cache-Control"] = "no-store"
        return resp

    except Exception as e:
        log.error(f"Fehler in urlproxy bei {target} von IP {ip}: {e}", exc_info=True)
        return _error(502, "Inhalt konnte nicht geladen werden", "Bitte Netzwerk/Zielserver prüfen.")


# Hilfsfunktionen
def zip_folder(base_dir, folder_name):
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, 'w', zipfile.ZIP_DEFLATED) as zf:
        folder_path = os.path.join(base_dir, folder_name)
        for root, _, files in os.walk(folder_path):
            for f in files:
                full = os.path.join(root, f)
                arc = os.path.relpath(full, start=base_dir)
                zf.write(full, arcname=arc)
    mem.seek(0)
    return mem, f"{folder_name}.zip"


def admin_download_ordner(use_directory, use_file, bucket, s3):
    log.warning(f"Befinde mich in admin_download_ordner...letzter Versuch mit Ordnerdownload")
    if os.path.exists(os.path.join(use_directory, use_file)):
        os.remove(os.path.join(use_directory, use_file))
    try:
        s3.download_directory(str_bucket_name=bucket, dir_path=os.path.join(use_directory, use_file))
    except Exception as e:
        log.error(f"admin_download_ordner auch erfolglos: {e}")
        return False
    else:
        log.info(f"Ordner {os.path.join(use_directory, use_file)} in admin_download_ordner erfolgreich heruntergeladen")
        return True
