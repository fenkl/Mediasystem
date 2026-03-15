import logging
from backend import db
from backend.db.models import LiveTicker, LivetickerZuClientgruppen, Clientgruppen
from backend.core.config import Config

config = Config()
log: logging.Logger = config.get_logger()


def get_all_livetickers():
    """Holt alle Liveticker aus der Datenbank."""
    res_liveticker = LiveTicker.query.all()
    lst_liveticker = []
    for result in res_liveticker:
        strStartzeit = result.zeit_ab.strftime("%d.%m.%Y, %H:%M:%S")
        strEndzeit = result.zeit_bis.strftime("%d.%m.%Y, %H:%M:%S")
        lst_liveticker.append({
            "LID": result.LID,
            "name": result.livetickername,
            "pgid": result.PGID,
            "text": result.text,
            "startzeit": strStartzeit,
            "endzeit": strEndzeit
        })
    return lst_liveticker


def get_liveticker_by_id(lid):
    """Sucht einen Liveticker nach ID."""
    return LiveTicker.query.get(lid)


def get_liveticker_by_name(name):
    """Sucht einen Liveticker nach Name."""
    return LiveTicker.query.filter_by(livetickername=name).first()


def create_liveticker(name, text, zeit_ab, zeit_bis, maid):
    """Erstellt einen neuen Liveticker."""
    try:
        new_ticker = LiveTicker(
            PGID=0,
            livetickername=name,
            text=text,
            zeit_ab=zeit_ab,
            zeit_bis=zeit_bis,
            bearbMAID=maid,
            bearbZeit=db.func.current_timestamp()
        )
        db.session.add(new_ticker)
        db.session.commit()
        log.info(f"Liveticker '{name}' erfolgreich von MAID {maid} erstellt.")
        return new_ticker
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Erstellen des Livetickers '{name}' durch MAID {maid}: {e}", exc_info=True)
        raise


def update_liveticker(lid, name, text, zeit_ab, zeit_bis, maid):
    """Aktualisiert einen bestehenden Liveticker."""
    try:
        existing_ticker = LiveTicker.query.get(lid)
        if not existing_ticker:
            log.warning(f"Update fehlgeschlagen: Liveticker mit LID {lid} nicht gefunden.")
            return None

        existing_ticker.livetickername = name
        existing_ticker.text = text
        existing_ticker.zeit_ab = zeit_ab
        existing_ticker.zeit_bis = zeit_bis
        existing_ticker.bearbMAID = maid
        existing_ticker.bearbZeit = db.func.current_timestamp()

        db.session.commit()
        log.info(f"Liveticker '{name}' (LID: {lid}) erfolgreich von MAID {maid} aktualisiert.")
        return existing_ticker
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Aktualisieren des Livetickers '{name}' (LID: {lid}): {e}", exc_info=True)
        raise


def delete_liveticker_data(liveticker_id):
    """Löscht einen Liveticker und seine Zuordnungen."""
    try:
        liveticker = LiveTicker.query.get(liveticker_id)
        if not liveticker:
            log.warning(f"Löschen fehlgeschlagen: Liveticker mit ID {liveticker_id} nicht gefunden.")
            return False

        name = liveticker.livetickername
        # Zuordnungen löschen
        LivetickerZuClientgruppen.query.filter_by(LID=liveticker_id).delete()

        db.session.delete(liveticker)
        db.session.commit()
        log.info(f"Liveticker '{name}' (ID: {liveticker_id}) erfolgreich gelöscht.")
        return True
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Löschen des Livetickers (ID: {liveticker_id}): {e}", exc_info=True)
        raise


def get_liveticker_assignments(liveticker_id):
    """Holt alle Clientgruppen und deren Zuordnungsstatus für einen Liveticker."""
    clientgruppen = Clientgruppen.query.distinct().all()
    zugeordnete_clientgruppen = LivetickerZuClientgruppen.query.filter_by(LID=liveticker_id).all()
    zugeordnete_cgids = [z.CGID for z in zugeordnete_clientgruppen]

    return clientgruppen, zugeordnete_cgids


def toggle_liveticker_assignment(lid, cgid, zugeordnet, maid):
    """Aktiviert oder deaktiviert die Zuordnung eines Livetickers zu einer Clientgruppe."""
    try:
        res_zuordnung = LivetickerZuClientgruppen.query.filter_by(LID=lid, CGID=cgid).first()

        if res_zuordnung and not zugeordnet:
            db.session.delete(res_zuordnung)
            db.session.commit()
            log.info(f"Zuordnung: Liveticker {lid} von Clientgruppe {cgid} durch MAID {maid} entfernt.")
            return "entfernt"
        elif not res_zuordnung and zugeordnet:
            neue_zuordnung = LivetickerZuClientgruppen(
                LID=lid, CGID=cgid, bearbMAID=maid, bearbZeit=db.func.current_timestamp()
            )
            db.session.add(neue_zuordnung)
            db.session.commit()
            log.info(f"Zuordnung: Liveticker {lid} zu Clientgruppe {cgid} durch MAID {maid} hinzugefügt.")
            return "hinzugefügt"

        return "unverändert"
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Ändern der Zuordnung (LID: {lid}, CGID: {cgid}): {e}", exc_info=True)
        raise

