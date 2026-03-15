import logging
import traceback
from datetime import datetime

from flask import jsonify, request, session
from flask_login import login_required
from . import admin_bp
from .utils import istAdminoderhatZugriffaufStationsgruppe
from ...services import liveticker_service

from backend.core.config import Config

config = Config()
log: logging.Logger = config.get_logger()
log.debug(f"admin.liveticker routes {__name__}")


@admin_bp.route("/getLiveticker", methods=["GET"])
@login_required
def getLiveticker():
    """
    Ruft alle verfügbaren Liveticker-Einträge aus der Datenbank ab.
    Formatiert die Start- und Endzeit und gibt eine Liste von Livetickern zurück.
    :return: JSON mit Erfolgsstatus und einer Liste von Liveticker-Daten.
    """
    lst_liveticker = liveticker_service.get_all_livetickers()
    return jsonify(success=True, message=lst_liveticker)


@admin_bp.route("/addLiveticker", methods=["POST"])
@login_required
def addLiveticker():
    """
    Erstellt oder aktualisiert einen Liveticker-Eintrag in der Datenbank.
    Nimmt Liveticker-Daten von einer POST-Anfrage entgegen und speichert sie,
    nachdem überprüft wurde, ob der Livetickername eindeutig ist und die Daten korrekt sind.
    Kann einen neuen Liveticker hinzufügen oder einen bestehenden aktualisieren, basierend auf dem Editiermodus.
    :return: JSON mit Erfolgsstatus und einer Nachricht über die durchgeführte Aktion.
    """

    intMaid = session["maid"]
    data = request.get_json(silent=True) or {}
    try:
        livetickername = data.get("name")
        text = data.get("text")
        zeit_ab_str = data.get("zeit_ab")
        zeit_bis_str = data.get("zeit_bis")
        edit_mode = data.get("edit_mode", False)
        alter_name = data.get("alter_name")
        lid = data.get("lid")

        # WICHTIG: edit_mode darf hier NICHT mehr im all() stehen, da False sonst einen Fehler auslöst!
        # Wir prüfen stattdessen, ob es explizit None ist (also gar nicht im JSON mitgesendet wurde).
        if not all([livetickername, text, zeit_ab_str, zeit_bis_str]) or edit_mode is None:
            log.warning(f"Eingabefelder fehlen oder sind inkorrekt, MAID: {intMaid}")
            return jsonify(success=False, error="Eingabefelder fehlen oder sind inkorrekt.")




        try:
            # Verschiedene Zeitformate probieren
            try:
                zeit_ab = datetime.strptime(zeit_ab_str, "%Y-%m-%dT%H:%M")
                zeit_bis = datetime.strptime(zeit_bis_str, "%Y-%m-%dT%H:%M")
            except ValueError:
                zeit_ab = datetime.strptime(zeit_ab_str, "%Y-%m-%dT%H:%M:%S")
                zeit_bis = datetime.strptime(zeit_bis_str, "%Y-%m-%dT%H:%M:%S")
        except ValueError:
            return jsonify(success=False, error="Ungültiges Datumsformat"), 400

        # Überprüfen, ob das Enddatum wirklich nach dem Startdatum liegt
        if zeit_bis <= zeit_ab:
            return jsonify(success=False, error="Das Enddatum muss nach dem Startdatum liegen.")

        if not livetickername:
            log.warning(f"Livetickername fehlt, MAID: {intMaid}")
            return jsonify(success=False, error=f"Livetickername fehlt")

        if len(livetickername) > 255:
            log.warning(f"Livetickername länger als 255 Zeichen, MAID: {intMaid}, Name: {livetickername}")
            return jsonify(success=False, error=f"Livetickername darf nicht länger als 255 Zeichen sein.")

        # Prüft auf "not edit_mode"
        if not edit_mode or (alter_name != livetickername and alter_name != ""):
            # Schauen ob es den Livetickernamen schon gibt
            if liveticker_service.get_liveticker_by_name(livetickername):
                log.info(f"Liveticker {livetickername} gibt's schon, MAID: {intMaid}")
                return jsonify(success=False,
                               error=f"Dieser Livetickername (\"{livetickername}\") existiert bereits")

        #  Prüft direkt auf den Boolean
        if edit_mode:
            # Finden des bestehenden Livetickers zum Bearbeiten
            updated_ticker = liveticker_service.update_liveticker(lid, livetickername, text, zeit_ab, zeit_bis,
                                                                  intMaid)
            if updated_ticker is None:
                log.warning(f"Kein Liveticker gefunden mit der ID: {lid}, MAID: {intMaid}")
                return jsonify(success=False, error="Kein entsprechender Liveticker gefunden.")

            log.info(f"LivetickerID {lid} von {intMaid} aktualisiert")
            return jsonify(success=True, message="Liveticker aktualisiert")

        # Erstellen eines neuen Liveticker Objekts
        liveticker_service.create_liveticker(livetickername, text, zeit_ab, zeit_bis, intMaid)
        log.info(f"Liveticker {livetickername} von {intMaid} hinzugefügt")
        return jsonify(success=True, message="Liveticker hinzugefügt")
    except Exception as e:
        tb = traceback.format_exc()
        log.error(f"Fehler beim Liveticker speichern: {e}\n{tb}\nMAID: {session['maid']}")
        return jsonify(success=False, error="Fehler beim Hinzufügen des Livetickers: " + str(e)), 500


@admin_bp.route("/deleteLiveticker", methods=["POST"])
@login_required
def deleteLiveticker():
    """
    Löscht einen Liveticker-Eintrag aus der Datenbank.
    Nimmt die Liveticker-ID von einer POST-Anfrage entgegen und versucht, den entsprechenden Eintrag zu löschen.
    :return: JSON mit Erfolgsstatus und einer Nachricht über die durchgeführte Aktion.
    """

    intMaid = session["maid"]
    data = request.get_json(silent=True) or {}
    LivetickerID = data.get("LID")
    if not LivetickerID:
        log.warning(f"Keine LivetickerID übergeben, MAID: {intMaid}")
        return jsonify(success=False, error="Fehler beim Löschen des Livetickers")

    try:
        success = liveticker_service.delete_liveticker_data(LivetickerID)
        if success:
            log.info(f"LivetickerID gelöscht: {LivetickerID}, MAID: {intMaid}")
            return jsonify(success=True, message="Liveticker erfolgreich gelöscht")
        else:
            log.error(f"LivetickerID {LivetickerID} nicht gefunden, MAID: {intMaid}")
            return jsonify(success=False, error="Liveticker nicht gefunden")
    except Exception as e:
        tb = traceback.format_exc()
        log.error(f"Fehler beim Löschen des Livetickers: {e}\n{tb}\nMAID:{intMaid}")
        return jsonify(success=False, error="Fehler beim Löschen des Livetickers")


@admin_bp.route("/getStationsgruppenzuLiveTickerZuordnung/<int:livetickerID>", methods=["GET"])
@login_required
def getStationsgruppenzuLiveTickerZuordnung(livetickerID: int):
    """
    Ruft alle Clientgruppen ab und bestimmt, welche davon einem bestimmten Liveticker zugeordnet sind.
    Nimmt die Liveticker-ID als Parameter und gibt eine Liste von Clientgruppen zurück,
    jeweils mit einer Markierung, ob sie dem Liveticker zugeordnet sind.
    :param livetickerID: Die eindeutige ID des Livetickers.
    :return: JSON mit Erfolgsstatus und Listen von Clientgruppen und deren Zuordnungsstatus.
    """
    intMaid = session["maid"]
    try:
        clientgruppen, zugeordnete_cgids = liveticker_service.get_liveticker_assignments(livetickerID)

        clientgruppen_daten = []
        for cg in clientgruppen:
            freigegeben = istAdminoderhatZugriffaufStationsgruppe(cg.clientgruppenname)
            clientgruppen_daten.append({
                "CGID": cg.CGID,
                "clientgruppenname": cg.clientgruppenname,
                "zugeordnet": cg.CGID in zugeordnete_cgids,  # Markieren, ob zugeordnet oder nicht
                "freigegeben": freigegeben
            })
        return jsonify(success=True, clientgruppen=clientgruppen_daten)
    except Exception as e:
        tb = traceback.format_exc()
        log.error(f"Fehler beim Holen der Stationsgruppenzuordnung des "
                  f"Livetickers: {e}, Traceback: {tb}, MAID: {intMaid}")
        return jsonify(success=False, error="Fehler beim Holen der Stationsgruppenzuordnung des Livetickers")


@admin_bp.route("/saveStationsgruppenzuLiveTickerZuordnung", methods=["POST"])
@login_required
def saveStationsgruppenzuLiveTickerZuordnung():
    """
    Aktualisiert die Zuordnung von Clientgruppen zu einem bestimmten Liveticker.
    Nimmt die Liveticker-ID, Clientgruppen-ID und Zuordnungsstatus von einer POST-Anfrage entgegen.
    Fügt die Zuordnung hinzu, wenn sie noch nicht existiert, oder entfernt sie, wenn sie nicht mehr
    zugeordnet sein soll.
    :return: JSON mit Erfolgsstatus und einer Nachricht über die durchgeführte Aktion.
    """

    intMaid = session["maid"]
    data = request.get_json(silent=True) or {}
    LID = data.get("LID") or data.get("lid")
    zugeordnet = data.get("zugeordnet")
    CGID = data.get("cgid")
    if CGID is not None:
        CGID = int(CGID)

    if LID is None or CGID is None or zugeordnet is None:
        log.error(f"Nicht genügend Daten bereitgestellt, LID: {LID}, zugeordnet: {zugeordnet},"
                  f" CGID: {CGID} MAID: {intMaid}")
        return jsonify(success=False, error="Interner Fehler"), 400

    try:
        # Clientgruppen-Info holen, um Zugriff zu prüfen
        # TODO: Service!
        from backend.db.models import Clientgruppen
        res_clientgruppe = Clientgruppen.query.get(CGID)
        if not res_clientgruppe:
            log.error(f"Clientgruppe mit CGID: {CGID} nicht gefunden, MAID: {intMaid}")
            return jsonify(success=False, error="Clientgruppe nicht gefunden"), 404

        # Prüfen, ob der Benutzer Zugriff auf die Stationsgruppe hat oder Admin ist
        if not istAdminoderhatZugriffaufStationsgruppe(res_clientgruppe.clientgruppenname):
            log.error(f"Benutzer {intMaid} hat keinen Zugriff auf Clientgruppe {CGID}")
            return jsonify(success=False, error=f"Stationsgruppe \"{res_clientgruppe.clientgruppenname}\" nicht "
                                                f"für dich freigegeben"), 403

        action = liveticker_service.toggle_liveticker_assignment(LID, CGID, zugeordnet, intMaid)

        if action == "unverändert":
            log.warning(f"Zustand wurde nicht geändert, {intMaid}")
            return jsonify(success=True, message="Keine Änderung erforderlich")

        log.info(f"Zuordnung von {intMaid} {action}")
        return jsonify(success=True, message=f"Zuordnung {action}")

    except Exception as e:
        tb = traceback.format_exc()
        log.error(f"Fehler beim Speichern der Zuordnung: {e}, {tb}, MAID: {intMaid}")
        return jsonify(success=False, error="Interner Fehler bei Speichern der Zuordnung"), 500

