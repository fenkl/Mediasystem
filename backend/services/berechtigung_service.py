import logging
from backend import db
from backend.db.models import (
    MediaSystemBenutzer, Mitarbeiter, Profilgruppe, Clientgruppen,
    Stationsrechte, Profilgruppenrechte
)
from backend.core.config import Config

config = Config()
log: logging.Logger = config.get_logger()

def get_group_permissions(group_name: str, mode: str) -> list:
    """
    Holt die Berechtigungen für eine Gruppe (Stations- oder Profilgruppe).
    """
    log.debug(f"Hole Berechtigungen für {mode}: {group_name}")

    try:
        if mode == "stationsgruppe":
            group = Clientgruppen.query.filter_by(clientgruppenname=group_name).first()
        else:
            group = Profilgruppe.query.filter_by(profilgruppenname=group_name).first()

        if not group:
            log.error(f"{mode} '{group_name}' nicht gefunden.")
            return None

        # Alle MediaSystem-Benutzer MAIDs
        mediasystem_benutzer = db.session.query(MediaSystemBenutzer.MAID).all()
        maids = [benutzer.MAID for benutzer in mediasystem_benutzer]

        nutzerdaten = []
        inhaber_maid = group.inhaberMAID
        inhaber_daten = Mitarbeiter.query.filter_by(MAID=inhaber_maid).first()
        inhaber_vorname = inhaber_daten.vorname if inhaber_daten else ""
        inhaber_nachname = inhaber_daten.nachname if inhaber_daten else ""

        for maid in maids:
            if maid == inhaber_maid:
                continue

            nutzer = Mitarbeiter.query.filter_by(MAID=maid).first()
            if not nutzer:
                continue

            if mode == "stationsgruppe":
                is_released = db.session.query(Stationsrechte).filter(
                    (Stationsrechte.CGID == group.CGID) & (Stationsrechte.MAID == maid)
                ).first() is not None
            else:
                is_released = db.session.query(Profilgruppenrechte).filter(
                    (Profilgruppenrechte.PGID == group.PGID) & (Profilgruppenrechte.MAID == maid)
                ).first() is not None

            nutzerdaten.append({
                "MAID": nutzer.MAID,
                "Vorname": nutzer.vorname,
                "Nachname": nutzer.nachname,
                "freigegeben": is_released,
                "inhaberMaid": inhaber_maid,
                "inhaberVorname": inhaber_vorname,
                "inhaberNachname": inhaber_nachname
            })

        log.info(f"Berechtigungen für {mode} '{group_name}' erfolgreich geladen ({len(nutzerdaten)} Nutzer).")
        return nutzerdaten

    except Exception as e:
        log.error(f"Fehler beim Abrufen der Gruppenberechtigungen für {mode} '{group_name}': {e}", exc_info=True)
        raise


def update_group_permissions(mode: str, group_identifier: str, user_data_list: list, admin_maid: int):
    """
    Aktualisiert die Berechtigungen für eine Gruppe.
    """
    log.info(f"Aktualisiere Berechtigungen für {mode} '{group_identifier}' durch MAID {admin_maid}.")

    try:
        if mode == "profilgruppe":
            group = Profilgruppe.query.filter_by(profilgruppenname=group_identifier).first()
        else:
            group = Clientgruppen.query.filter_by(clientgruppenname=group_identifier).first()

        if not group:
            log.error(f"{mode} '{group_identifier}' nicht gefunden.")
            raise ValueError(f"{mode.capitalize()} nicht gefunden.")

        for data in user_data_list:
            edit_maid = data.get("MAID")
            is_released = data.get("istFreigegeben")

            if mode == "profilgruppe":
                permission = Profilgruppenrechte.query.filter_by(MAID=edit_maid, PGID=group.PGID).first()
            else:
                permission = Stationsrechte.query.filter_by(MAID=edit_maid, CGID=group.CGID).first()

            if is_released:
                if not permission:
                    if mode == "profilgruppe":
                        permission = Profilgruppenrechte(
                            MAID=edit_maid, PGID=group.PGID, bearbMAID=admin_maid,
                            bearbZeit=db.func.current_timestamp()
                        )
                    else:
                        permission = Stationsrechte(
                            MAID=edit_maid, CGID=group.CGID, bearbMAID=admin_maid,
                            bearbZeit=db.func.current_timestamp()
                        )
                    db.session.add(permission)
            else:
                if permission:
                    db.session.delete(permission)

        db.session.commit()
        log.info(f"Berechtigungen für {mode} '{group_identifier}' erfolgreich durch MAID {admin_maid} aktualisiert.")

    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Aktualisieren der Berechtigungen für {mode} '{group_identifier}': {e}", exc_info=True)
        raise
