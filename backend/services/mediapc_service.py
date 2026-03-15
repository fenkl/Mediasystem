import logging
from datetime import datetime
from backend import db
from backend.db.models import (
    ProfilInhalt, Profilgruppe, Clients, ClientszuClientgruppen,
    ClientgruppeZuProfilgruppe, LiveTicker, LivetickerZuClientgruppen
)
from backend.core.config import Config

config: Config = Config()
log: logging.Logger = config.get_logger()


def get_playlist_data_for_ip(ip: str, current_url_index: int) -> dict:
    """
    Ermittelt anhand der IP-Adresse die nächste anzuzeigende URL,
    die Anzeigedauer und den aktuellen Liveticker.
    """
    log.info(f"Playlist-Abfrage für IP '{ip}' mit Index {current_url_index}")
    # 1. Profilgruppen passend zur Client-IP ermitteln
    profilgruppen_query = db.session.query(
        ClientgruppeZuProfilgruppe.PGID,
        ClientgruppeZuProfilgruppe.CGID
    ).join(
        ClientszuClientgruppen, ClientgruppeZuProfilgruppe.CGID == ClientszuClientgruppen.CGID
    ).join(
        Clients, ClientszuClientgruppen.CID == Clients.CID
    ).filter(
        Clients.ip == ip
    ).all()

    if not profilgruppen_query:
        log.warning(f"Keine Profilgruppe für IP '{ip}' gefunden.")
        return {"error": "no_profile_group", "status": 404}

    lst_profilplan = []
    liveticker_text = ""

    for pgid, cgid in profilgruppen_query:
        # Liveticker ermitteln
        jetzt = datetime.now()
        ticker_list = db.session.query(
            LiveTicker.LID, LiveTicker.livetickername, LiveTicker.text
        ).join(
            LivetickerZuClientgruppen, LiveTicker.LID == LivetickerZuClientgruppen.LID
        ).filter(
            LivetickerZuClientgruppen.CGID == cgid,
            LiveTicker.zeit_ab <= jetzt,
            LiveTicker.zeit_bis >= jetzt
        ).order_by(LiveTicker.LID).all()

        if ticker_list:
            liveticker_text = " ".join([f"{t.text} pic_replace" for t in ticker_list])

        # Profilplan laden
        profilplaene = ProfilInhalt.query.filter_by(PGID=pgid, aktiv=1).order_by(ProfilInhalt.nummer_reihenfolge).all()
        for plan in profilplaene:
            lst_profilplan.append((plan, pgid))

    if not lst_profilplan:
        log.warning(f"Keine aktiven Profileinträge für IP '{ip}' gefunden.")
        return {"error": "no_profile_entries", "status": 404,
                "groups": [dict(row._mapping) for row in profilgruppen_query]}

    # Index bestimmen
    if current_url_index >= len(lst_profilplan):
        current_url_index = 0

    # Aktuellen Eintrag extrahieren
    obj_aktueller_eintrag, aktuelle_pgid = lst_profilplan[current_url_index]

    log.info(f"IP '{ip}' zeigt Eintrag '{obj_aktueller_eintrag.pfad}' (Index: {current_url_index})")

    dauer = obj_aktueller_eintrag.dauer_sekunden
    # Single-Item „Keepalive“
    if len(lst_profilplan) == 1 and obj_aktueller_eintrag.dateityp != "pdf":
        dauer = max(dauer or 0, 60)

    # Profilgruppenordner abfragen (wichtig für PDF)
    row = db.session.query(Profilgruppe.gruppenordner).filter(Profilgruppe.PGID == aktuelle_pgid).first()
    gruppenordner = row[0] if row else None

    return {
        "success": True,
        "url": obj_aktueller_eintrag.pfad,
        "duration": dauer,
        "type": obj_aktueller_eintrag.dateityp,
        "auto_scroll": obj_aktueller_eintrag.auto_scroll,
        "current_url_index": current_url_index + 1,  # nächster Index
        "pgid": aktuelle_pgid,
        "liveticker": liveticker_text,
        "int_aktuellerStand": obj_aktueller_eintrag.aktuellerStand,
        "gruppenordner": gruppenordner
    }
