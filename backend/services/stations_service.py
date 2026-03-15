import logging
from backend import db
from backend.db.models import (
    Clientgruppen, Clients, ClientszuClientgruppen,
    Stationsrechte, Profilgruppe, ClientgruppeZuProfilgruppe
)
from backend.core.config import Config

config = Config()
log: logging.Logger = config.get_logger()


def get_clients_for_station_group(group_name: str) -> list:
    """Gibt eine Liste von Client-Namen für eine Stationsgruppe zurück."""
    group = Clientgruppen.query.filter_by(clientgruppenname=group_name).first()
    if not group:
        log.warning(f"Stationsgruppe '{group_name}' nicht gefunden.")
        return None

    res = db.session.query(Clients).join(
        ClientszuClientgruppen, Clients.CID == ClientszuClientgruppen.CID
    ).filter(
        ClientszuClientgruppen.CGID == group.CGID,
        Clients.aktiv == 1
    ).all()

    log.info(f"Anzahl Clients für Gruppe '{group_name}' gefunden: {len(res)}")
    return [c.name for c in res]


def get_all_stations_data(maid: int, is_admin: bool) -> list:
    """Holt alle aktiven Stationen. Non-Admins brauchen mind. 1 freigegebene Gruppe."""
    if not is_admin:
        has_access = db.session.query(Clientgruppen.CGID).join(
            Stationsrechte, Clientgruppen.CGID == Stationsrechte.CGID
        ).filter(Stationsrechte.MAID == maid).first()

        if not has_access:
            log.warning(f"MAID {maid} hat keinen Zugriff auf Stationen.")
            return None  # Signalisiert: Keine Berechtigung

    clients = Clients.query.filter(Clients.aktiv == 1).all()
    log.info(f"MAID {maid} (Admin: {is_admin}) fragt {len(clients)} Stationen ab.")
    return [{"CID": c.CID, "name": c.name, **({"ip": c.ip} if is_admin else {})} for c in clients]


def create_station_group(name: str, maid: int):
    """Legt eine neue Stationsgruppe an."""
    try:
        neue_gruppe = Clientgruppen(clientgruppenname=name, inhaberMAID=maid, bearbZeit=db.func.current_timestamp())
        db.session.add(neue_gruppe)
        db.session.commit()
        log.info(f"Stationsgruppe '{name}' wurde erfolgreich von MAID {maid} erstellt.")
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Erstellen der Stationsgruppe '{name}' durch MAID {maid}: {e}", exc_info=True)
        raise


def delete_station_group_data(group: Clientgruppen):
    """Löscht eine Stationsgruppe und ihre Zuordnungen."""
    try:
        cgid = group.CGID
        name = group.clientgruppenname
        ClientszuClientgruppen.query.filter_by(CGID=cgid).delete()
        Stationsrechte.query.filter_by(CGID=cgid).delete()
        db.session.delete(group)
        db.session.commit()
        log.info(f"Stationsgruppe '{name}' (CGID: {cgid}) wurde erfolgreich gelöscht.")
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Löschen der Stationsgruppe (CGID: {group.CGID}): {e}", exc_info=True)
        raise


def create_station(name: str, ip: str, bemerkung: str):
    """Legt einen neuen Client (Station) an."""
    try:
        neue_station = Clients(
            name=name, ip=ip, aufloesung_breite=0, aufloesung_hoehe=0,
            bemerkung=bemerkung, aktiv=1
        )
        db.session.add(neue_station)
        db.session.commit()
        log.info(f"Station '{name}' ({ip}) erfolgreich erstellt.")
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Erstellen der Station '{name}' ({ip}): {e}", exc_info=True)
        raise


def delete_station_data(station: Clients):
    """Löscht einen Client und dessen Zuordnungen."""
    try:
        cid = station.CID
        name = station.name
        ClientszuClientgruppen.query.filter_by(CID=cid).delete()
        db.session.delete(station)
        db.session.commit()
        log.info(f"Station '{name}' (CID: {cid}) erfolgreich gelöscht.")
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Löschen der Station '{station.name}' (CID: {station.CID}): {e}", exc_info=True)
        raise


def toggle_station_group_assignment(group: Clientgruppen, station: Clients, zugeordnet: bool, maid: int) -> str:
    """Verknüpft eine Station mit einer Gruppe oder löst die Verknüpfung."""
    try:
        res_zuordnung = ClientszuClientgruppen.query.filter_by(CGID=group.CGID, CID=station.CID).first()

        if res_zuordnung and not zugeordnet:
            db.session.delete(res_zuordnung)
            db.session.commit()
            log.info(f"Zuordnung: Station '{station.name}' von Gruppe '{group.clientgruppenname}' durch MAID {maid} entfernt.")
            return "entfernt"
        elif not res_zuordnung and zugeordnet:
            neueZuordnung = ClientszuClientgruppen(
                CGID=group.CGID, CID=station.CID, bearbMAID=maid, bearbZeit=db.func.current_timestamp()
            )
            db.session.add(neueZuordnung)
            db.session.commit()
            log.info(f"Zuordnung: Station '{station.name}' zur Gruppe '{group.clientgruppenname}' durch MAID {maid} hinzugefügt.")
            return "hinzugefügt"

        return "unverändert"
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Ändern der Zuordnung (Station: {station.name}, Gruppe: {group.clientgruppenname}): {e}", exc_info=True)
        raise


def get_profile_groups_for_station(station: Clients) -> dict:
    """Findet heraus, welche Profilpläne auf einer bestimmten Station laufen."""
    clientgruppen = ClientszuClientgruppen.query.filter_by(CID=station.CID).all()
    zuordnungen = {}

    for cg in clientgruppen:
        profilgruppen_ids = [z.PGID for z in ClientgruppeZuProfilgruppe.query.filter_by(CGID=cg.CGID).all()]
        profilgruppennamen = []
        for pgid in profilgruppen_ids:
            pg = Profilgruppe.query.filter_by(PGID=pgid).first()
            if pg:
                profilgruppennamen.append(pg.profilgruppenname)

        cg_name = Clientgruppen.query.filter_by(CGID=cg.CGID).first().clientgruppenname
        zuordnungen[cg_name] = profilgruppennamen

    return zuordnungen


def get_profile_groups_for_station_group(group: Clientgruppen) -> list:
    """Holt die Namen aller Profilgruppen, die dieser Stationsgruppe zugewiesen sind."""
    profilgruppen_ids = set([z.PGID for z in ClientgruppeZuProfilgruppe.query.filter_by(CGID=group.CGID).all()])
    namen = []
    for pgid in profilgruppen_ids:
        pg = Profilgruppe.query.filter_by(PGID=pgid).first()
        if pg:
            namen.append(pg.profilgruppenname)
    return namen

