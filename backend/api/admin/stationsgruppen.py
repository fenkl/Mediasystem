import logging
import re
import traceback

from flask import request, jsonify, session, g
from flask_login import login_required

from backend import db
from backend.db.models import Clientgruppen, Clients, ClientszuClientgruppen # TODO: alles zu service
from ...services import stations_service

from . import admin_bp
from .utils import admin_required, istAdminoderhatZugriffaufStationsgruppe, istAdmin, check_station_group_access

from backend.core.config import Config

config = Config()
log: logging.Logger = config.get_logger()
log.debug(f"admin.stationsgruppen routes {__name__}")


@admin_bp.route("/getStationsgruppenzuClientsZuordnung/<string:stationsgruppe>", methods=["GET"])
@login_required
@check_station_group_access
def getStationsgruppenzuClientsZuordnung(stationsgruppe):
    clients = stations_service.get_clients_for_station_group(g.stationsgruppe)
    if clients is None:
        return jsonify(success=False, error="Stationsgruppe nicht gefunden"), 404
    return jsonify(success=True, message=clients)


@admin_bp.route("/getStations", methods=["GET"])
@login_required
def getStations():
    clients_data = stations_service.get_all_stations_data(session["maid"], istAdmin())
    if clients_data is None:
        return jsonify(success=False, error="Es sind keine Stationsgruppen für dich freigegeben.")
    return jsonify(success=True, message=clients_data)


@admin_bp.route("/getStationsgruppen", methods=["GET"])
@login_required
def getStationsgruppen():
    booAdmin = istAdmin()
    clientgruppen = Clientgruppen.query.all()

    if not clientgruppen:
        return jsonify(success=False, error="Es existieren keine Stationsgruppen.")

    stations_data = [
        {"TAGID": cg.CGID, "tagname": cg.clientgruppenname}
        for cg in clientgruppen if istAdminoderhatZugriffaufStationsgruppe(cg.clientgruppenname)
    ]

    if not stations_data:
        return jsonify(success=False, error="Bisher wurden keine Stationsgruppen für dich freigegeben.")
    return jsonify(success=True, message=stations_data, booAdmin=booAdmin)


@admin_bp.route("/addStationsgruppe", methods=["POST"])
@login_required
@admin_required
def addStationsgruppe():
    data = request.get_json(silent=True) or {}
    stationsgruppenname = data.get("stationsgruppe")
    intMaid = session["maid"]

    if not stationsgruppenname or len(stationsgruppenname) < 4:
        error_message = "Stationsgruppenname zu kurz (mind. 4 Zeichen) oder fehlt"
        log.warning(f"{intMaid}: error_message: {error_message}")
        return jsonify(success=False, error=error_message), 400

    if Clientgruppen.query.filter_by(clientgruppenname=stationsgruppenname).first():
        error_message = f"Stationsgruppe '{stationsgruppenname}' existiert bereits."
        log.warning(f"{intMaid}: error_message: {error_message}")
        return jsonify(success=False, error=f"Stationsgruppe '{stationsgruppenname}' existiert bereits."), 400

    try:
        stations_service.create_station_group(stationsgruppenname, intMaid)
        log.info(f"Stationsgruppe '{stationsgruppenname}' von MAID: {intMaid} hinzugefügt.")
        return jsonify(success=True, message=f"Stationsgruppe '{stationsgruppenname}' hinzugefügt."), 201
    except Exception as e:
        db.session.rollback()
        log.error(f"{intMaid} Fehler addStationsgruppe: {e}\n{traceback.format_exc()}")
        return jsonify(success=False, error="Interner Datenbankfehler"), 500


@admin_bp.route("/deleteStationsgruppe", methods=["DELETE"])
@login_required
@admin_required
@check_station_group_access
def deleteStationsgruppe():
    intMaid = session["maid"]
    stationsgruppe = Clientgruppen.query.filter_by(clientgruppenname=g.stationsgruppe).first()

    if not stationsgruppe:
        error_message = f"Stationsgruppe '{g.stationsgruppe}' nicht gefunden"
        log.warning(f"{intMaid}: error_message: {error_message}")
        return jsonify(success=False, error=error_message), 404

    try:
        stations_service.delete_station_group_data(stationsgruppe)
        log.info(f"Stationsgruppe '{g.stationsgruppe}' von {intMaid} gelöscht.")
        return jsonify(success=True, message="Stationsgruppe gelöscht!"), 200
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler deleteStationsgruppe: {e}\n{traceback.format_exc()}")
        return jsonify(success=False, error="Fehler beim Löschen der Stationsgruppe"), 500


@admin_bp.route("/addStation", methods=["POST"])
@login_required
@admin_required
def addStation():
    data = request.get_json(silent=True) or {}
    stationsname = data.get("neuestation", "")
    bemerkung = data.get("bemerkung", "")
    ip = data.get("ip", "")
    intMaid = session["maid"]

    if not stationsname or not ip:
        error_message = "Stationsname oder IP fehlt"
        log.warning(f"{intMaid}: error_message: {error_message}")
        return jsonify(success=False, error=error_message), 404

    if len(stationsname) < 4:
        error_message = "Stationsname zu kurz (mind. 4 Zeichen)"
        log.warning(f"{intMaid}: error_message: {error_message}")
        return jsonify(success=False, error=error_message), 404

    if not re.match(
            r"^(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$",
            ip):
        return jsonify(success=False, error=f"Ungültige IP-Adresse '{ip}'"), 400

    if Clients.query.filter_by(ip=ip).first():
        return jsonify(success=False, error=f"Eine Station mit der IP '{ip}' existiert bereits."), 400
    if Clients.query.filter_by(name=stationsname).first():
        return jsonify(success=False, error=f"Eine Station mit dem Namen '{stationsname}' existiert bereits."), 400

    try:
        stations_service.create_station(stationsname, ip, bemerkung)
        log.info(f"Station '{stationsname}' von MAID: {intMaid} hinzugefügt.")
        return jsonify(success=True, message=f"Station '{stationsname}' hinzugefügt."), 201
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler addStation: {e}\n{traceback.format_exc()}")
        return jsonify(success=False, error="Interner Datenbankfehler"), 500


@admin_bp.route("/deleteStation", methods=["DELETE"])
@login_required
@admin_required
def deleteStation():
    data = request.get_json(silent=True) or {}
    stationsname = data.get("station")  # WICHTIG: Frontend muss { "station": "Name" } schicken

    if not stationsname:
        return jsonify(success=False, error="Station fehlt im Request"), 400

    station = Clients.query.filter_by(name=stationsname).first()
    if not station:
        return jsonify(success=False, error=f"Station '{stationsname}' nicht gefunden"), 404

    try:
        stations_service.delete_station_data(station)
        log.info(f"Station '{stationsname}' von MAID {session['maid']} gelöscht.")
        return jsonify(success=True, message="Station gelöscht!"), 200
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler deleteStation: {e}\n{traceback.format_exc()}")
        return jsonify(success=False, error="Fehler beim Löschen der Station"), 500


@admin_bp.route("/saveStationszuStationsgruppenZuordnung", methods=["POST"])
@login_required
@check_station_group_access
def saveStationszuStationsgruppenZuordnung():
    intMaid = session["maid"]
    data = request.get_json(silent=True) or {}
    zugeordnet = data.get("zugeordnet")
    stationName = data.get("zugeordneteStationen")

    if not stationName or zugeordnet is None:
        return jsonify(success=False, error="Interner Fehler: Daten unvollständig"), 400

    stationsgruppe = Clientgruppen.query.filter_by(clientgruppenname=g.stationsgruppe).first()
    if not stationsgruppe:
        return jsonify(success=False, error="Stationsgruppe nicht gefunden"), 404

    try:
        station = Clients.query.filter_by(name=stationName).first()
        if not station:
            return jsonify(success=False, error="Station nicht gefunden"), 404

        action = stations_service.toggle_station_group_assignment(stationsgruppe, station, zugeordnet, intMaid)

        if action == "unverändert":
            return jsonify(success=True, message="Keine Änderung erforderlich")

        log.info(f"Zuordnung für {stationName} zu {g.stationsgruppe} von MAID {intMaid} {action}.")
        return jsonify(success=True, message=f"Zuordnung {action}")

    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler saveZuordnung: {e}\n{traceback.format_exc()}")
        return jsonify(success=False, error="Fehler beim Speichern der Zuordnung"), 500


@admin_bp.route("/getStationenzuProfilgruppen/<string:station>", methods=["GET"])
@login_required
def getStationenzuProfilgruppen(station):
    try:
        client = Clients.query.filter_by(name=station).first()
        if not client:
            return jsonify(success=False, error="Station nicht gefunden"), 404

        zuordnungen = stations_service.get_profile_groups_for_station(client)

        lstZuordnungen = []
        for cg_name, pg_namen in zuordnungen.items():
            if not pg_namen:
                lstZuordnungen.append(f"Stationsgruppe '{cg_name}' ist keinen Profilgruppen zugeordnet")
            else:
                lstZuordnungen.append(f"Stationsgruppe '{cg_name}' hat Profilgruppen: {', '.join(pg_namen)}")

        return jsonify(success=True, message=lstZuordnungen, client_ip=client.ip, admin=istAdmin()), 200
    except Exception as e:
        log.error(f"Fehler getStationenzuProfilgruppen: {e}\n{traceback.format_exc()}")
        return jsonify(success=False, error="Fehler beim Holen der Stationendetails"), 500


@admin_bp.route("/getStationsgruppenzuProfilgruppen/<string:stationsgruppe>", methods=["GET"])
@login_required
@check_station_group_access
def getStationsgruppenzuProfilgruppen(stationsgruppe):
    try:
        clientgruppe = Clientgruppen.query.filter_by(clientgruppenname=g.stationsgruppe).first()
        if not clientgruppe:
            return jsonify(success=False, message="Stationsgruppe nicht gefunden"), 404

        profilgruppen = stations_service.get_profile_groups_for_station_group(clientgruppe)
        return jsonify(success=True, message=profilgruppen)
    except Exception as e:
        log.error(f"Fehler getStationsgruppenzuProfilgruppen: {e}\n{traceback.format_exc()}")
        return jsonify(success=False, error="Fehler beim Holen der Details"), 500


@admin_bp.route("/getStationzuStationsgruppenZuordnung/<string:station>", methods=["GET"])
@login_required
def getStationzuStationsgruppenZuordnung(station):
    try:
        client = Clients.query.filter_by(name=station, aktiv=1).first()
        if not client:
            return jsonify(success=False, error="Station nicht gefunden"), 404

        res = db.session.query(Clientgruppen.clientgruppenname).join(
            ClientszuClientgruppen, Clientgruppen.CGID == ClientszuClientgruppen.CGID
        ).filter(ClientszuClientgruppen.CID == client.CID).all()

        gruppen = [name for (name,) in res if istAdminoderhatZugriffaufStationsgruppe(name)]
        return jsonify(success=True, message=gruppen), 200
    except Exception as e:
        log.error(f"Fehler getStationzuStationsgruppenZuordnung: {e}\n{traceback.format_exc()}")
        return jsonify(success=False, error="Interner Serverfehler"), 500

