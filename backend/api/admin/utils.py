import os
import traceback
import logging
from functools import wraps
from urllib.parse import unquote
from flask import jsonify, session, current_app, request, g
from sqlalchemy import and_
from backend import db
from backend.db.models import Profilgruppe, Clientgruppen, \
    Stationsrechte, Profilgruppenrechte
from backend.core.config import Config

config = Config()
log: logging.Logger = config.get_logger()
log.debug(f"admin.utils routes {__name__}")


def istAdminoderhatZugriffAufProfilgruppe(profilgruppe) -> bool:
    """
    Überprüft, ob der aktuelle Benutzer ein Administrator ist, der Besitzer der angegebenen Profilgruppe oder
    für die Profilgruppe freigegeben ist.
    :param profilgruppe: Name der Profilgruppe
    :return: True, wenn Benutzer Admin, Inhaber oder freigegeben ist, sonst False
    """
    # Überprüfen, ob der Benutzer ein Admin ist
    if session.get("admin") == 1:
        return True

    # Prüfen, ob der Benutzer der Inhaber der Profilgruppe ist oder für die Profilgruppe freigegeben ist
    pg = db.session.query(Profilgruppe).filter(Profilgruppe.profilgruppenname == profilgruppe).first()

    # Wenn die Profilgruppe nicht existiert, kann der Benutzer weder Inhaber noch freigegeben sein
    if not pg:
        return False

    # Überprüfen, ob der Benutzer der Inhaber ist
    if pg.inhaberMAID == session.get("maid"):
        return True

    # Überprüfen, ob der Benutzer für die Profilgruppe freigegeben ist
    pg_rechte = db.session.query(Profilgruppenrechte).filter(
        and_(
            Profilgruppenrechte.PGID == pg.PGID,
            Profilgruppenrechte.MAID == session.get("maid")
        )
    ).first()

    return pg_rechte is not None


def istAdminoderhatZugriffaufStationsgruppe(stationsgruppe) -> bool:
    """
    Überprüft, ob der aktuelle Benutzer ein Administrator ist oder Zugriff auf angegebene Stationsgruppe hat.
    :param stationsgruppe: Name der Stationsgruppe
    :return: True, wenn Benutzer Admin oder berechtigt ist, sonst False
    """
    intMaid = session["maid"]
    if session["admin"] == 1:
        return True
    res_clientgruppe = db.session.query(
        Clientgruppen
    ).filter(
        Clientgruppen.clientgruppenname == stationsgruppe
    ).first()

    if not res_clientgruppe:
        return False

    if res_clientgruppe.inhaberMAID == intMaid:
        return True

    stationsgruppenZugriffe = db.session.query(
        Stationsrechte
    ).filter(
        (Stationsrechte.CGID == res_clientgruppe.CGID)
    ).all()

    if stationsgruppenZugriffe is None:
        return False
    try:
        for zugriffe in stationsgruppenZugriffe:
            if zugriffe.MAID == intMaid:
                return True
    except Exception as e:
        tb = traceback.format_exc()
        log.error(f"Exception: {intMaid}: {e}\n{tb}")
        return False
    return False


def istAdminOderInhaberProfilgruppe(profilgruppe) -> bool:
    """
    STRENGE PRÜFUNG: Darf nur True zurückgeben, wenn der User ein Admin ist
    oder der tatsächliche Besitzer (Inhaber) der Profilgruppe.
    Normale freigegebene User bekommen hier False!
    """
    if session.get("admin") == 1:
        return True

    pg = db.session.query(Profilgruppe).filter(Profilgruppe.profilgruppenname == profilgruppe).first()

    if not pg:
        return False

    return pg.inhaberMAID == session.get("maid")

def istAdminOderInhaberStationsgruppe(stationsgruppe) -> bool:
    """
    STRENGE PRÜFUNG: Darf nur True zurückgeben, wenn der User ein Admin ist
    oder der tatsächliche Besitzer (Inhaber) der Stationsgruppe.
    """
    if session.get("admin") == 1:
        return True

    cg = db.session.query(Clientgruppen).filter(Clientgruppen.clientgruppenname == stationsgruppe).first()

    if not cg:
        return False

    return cg.inhaberMAID == session.get("maid")


def admin_required(f):
    @wraps(f)
    def check_admin(*args, **kwargs):
        """
        Überprüft, ob der aktuelle Benutzer Administratorrechte hat.
        Falls nicht, wird eine Warnung protokolliert und eine 403-Antwort zurückgegeben.
        """
        intMaid = session.get("maid")
        if not istAdmin():
            log.warning(f"Keine Berechtigung für MAID {intMaid}. Aufruf aus Funktion: {f.__name__}")
            return jsonify(success=False, error="Keine Berechtigung"), 403
        return f(*args, **kwargs)

    return check_admin


def extract_profilgruppe_from_request(**kwargs):
    profilgruppe = None

    # JSON prüfen
    if request.is_json:
        data = request.get_json(silent=True)
        if isinstance(data, list) and data:
            profilgruppe = data[0].get("profilgruppe")
        elif isinstance(data, dict):
            profilgruppe = data.get("profilgruppe")

    # Formulardaten NUR bei POST/PUT prüfen!
    if not profilgruppe and request.method in ["POST", "PUT", "PATCH"]:
        profilgruppe = request.form.get("profilgruppe")

    # URL-Parameter und kwargs prüfen
    if not profilgruppe:
        profilgruppe = request.args.get("profilgruppenname") or kwargs.get("profilgruppe")

    # URL-decodieren
    if profilgruppe:
        profilgruppe = unquote(profilgruppe)

    return profilgruppe

"""
def extract_profilgruppe_from_request(**kwargs):
    profilgruppe = None

    if request.is_json:
        data = request.get_json(silent=True)
        if isinstance(data, list) and data:
            profilgruppe = data[0].get("profilgruppe")
        elif isinstance(data, dict):
            profilgruppe = data.get("profilgruppe")

    if not profilgruppe:
        profilgruppe = (
                request.form.get("profilgruppe")
                or request.args.get("profilgruppenname")
                or kwargs.get("profilgruppe")
        )

    # WICHTIG: Sobald wir ihn haben, direkt URL-decodieren (z.B. "%20" zu " ")
    if profilgruppe:
        profilgruppe = unquote(profilgruppe)

    return profilgruppe
"""

def check_profile_access(f):
    """
    Decorator: Prüft, ob ein Profilgruppenname im Request vorhanden ist
    und ob der aktuelle User (MAID) darauf zugreifen darf.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        profilgruppe = extract_profilgruppe_from_request(**kwargs)

        if not profilgruppe:
            log.warning(f"Profilgruppe fehlt im Request, {request.remote_addr}")
            return jsonify(success=False, error="Profilgruppe fehlt im Request"), 400

        if not istAdminoderhatZugriffAufProfilgruppe(profilgruppe):
            maid = session.get("maid", "Unbekannt")
            log.warning(f"Kein Zugriff auf Profilgruppe '{profilgruppe}' für MAID: {maid}")
            return jsonify(success=False, error="Bereich nicht für dich freigegeben"), 403

        # WICHTIG: Wir speichern den perfekt sauberen Namen im globalen Request-Speicher 'g'
        g.profilgruppe = profilgruppe

        # (Optionaler Fallback für Routen mit URL-Parametern lassen wir drin)
        if "profilgruppe" in kwargs:
            kwargs["profilgruppe"] = profilgruppe

        return f(*args, **kwargs)

    return decorated_function


def istAdmin() -> bool:
    """
    Ermittelt anhand des Session-Objekts, ob der aktuelle Benutzer ein Administrator ist.
    :return: True, wenn der Benutzer ein Admin ist, sonst False
    """
    return session.get("admin", 0) == 1


def handle_exception(e, msg, intMaid):  # aktuell ungenutzt TODO: entweder so oder so wie es jetzt ist...
    tb = traceback.format_exc()
    log.error(f"{msg}: {e}\n{tb}\nMAID: {intMaid}")
    db.session.rollback()
    return jsonify(success=False, error=msg), 500


def exception_handler(msg):  # ungenutzt
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            intMaid = session.get("maid")
            try:
                return f(*args, **kwargs)
            except Exception as e:
                return handle_exception(e, msg, intMaid)
        return decorated_function
    return decorator

"""
@admin_bp.route("/checkSession", methods=["GET"])
@login_required
def checkSession():
    Überprüft, ob die aktuelle Session noch gültig ist.
    :return: JSON-Antwort, die den Erfolg oder Fehler der Operation anzeigt
    return jsonify(success=True, message="Session noch da")

@admin_bp.get("/")  # ergibt /api/admin/ bei Blueprint-Registrierung
@login_required
def index():  # ungenutzt
    ""
    Ehemalige HTML-Startseite des Admin-Bereichs → jetzt nur JSON mit Basisinfos,
    Frontend rendert die eigentliche Oberfläche.
    
    booAdmin = istAdmin()
    username = session.get("username", "")
    username_admin = f"{username} (Admin)" if booAdmin else username
    return jsonify(
        ok=True,
        user={
            "username": username,
            "vorname": session.get("vorname"),
            "nachname": session.get("nachname"),
            "admin": booAdmin,
        },
        display_name=username_admin,
    )
"""

def get_file_version(file_path):  # ungenutzt
        # Erhalte das Änderungsdatum der Datei
    file_path = os.path.join(current_app.config.get("APP_DIR"), file_path)
    return str(int(os.path.getmtime(file_path)))




def extract_station_group_from_request(**kwargs):
    group = None

    if request.is_json:
        data = request.get_json(silent=True)
        if isinstance(data, dict):
            # Wir fangen alle Varianten ab, die das Frontend schicken könnte
            group = data.get("stationsgruppe") or data.get("stationsgruppenname") or data.get("stationsgruppenName")
        elif isinstance(data, str):
            group = data

    if not group:
        group = (
                request.form.get("stationsgruppe")
                or request.args.get("stationsgruppe")
                or kwargs.get("stationsgruppe")
        )

    if group:
        from urllib.parse import unquote
        group = unquote(group)

    return group


def check_station_group_access(f):
    """
    Decorator: Prüft, ob eine Stationsgruppe im Request vorhanden ist
    und ob der aktuelle User (MAID) darauf zugreifen darf.
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        group = extract_station_group_from_request(**kwargs)

        if not group:
            log.warning(f"Stationsgruppe fehlt im Request, {request.remote_addr}")
            return jsonify(success=False, error="Stationsgruppe fehlt im Request"), 400

        if not istAdminoderhatZugriffaufStationsgruppe(group):
            maid = session.get("maid", "Unbekannt")
            log.warning(f"Kein Zugriff auf Stationsgruppe '{group}' für MAID: {maid}")
            return jsonify(success=False, error="Bereich nicht für dich freigegeben"), 403

        # Sauber in g ablegen für die Route
        g.stationsgruppe = group

        # Kwargs überschreiben, falls es aus der URL kam
        if "stationsgruppe" in kwargs:
            kwargs["stationsgruppe"] = group

        return f(*args, **kwargs)

    return decorated_function
