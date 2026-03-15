from backend.db.models import Mitarbeiter, LiveTicker
from backend import db
from datetime import datetime, timedelta
import logging
from backend.core.config import Config
config = Config()
log: logging.Logger = config.get_logger()



def holeGeburtstageHeute(app):
    with app.app_context():
        try:
            log.info("Hole Geburtstage heute...")
            # TODO: es werden hier i.d.R. mehr Leute angezeigt, als im MA-Portal, wieso?
            datNow = datetime.now()
            users = Mitarbeiter.query.filter(
                Mitarbeiter.personalstatus == "eingestellt",
                Mitarbeiter.standort != "Antalya",
                Mitarbeiter.standort != "Prishtina",
                Mitarbeiter.standort != "Istanbul",
                Mitarbeiter.standort != "Athen",
                Mitarbeiter.geburtstagsfreigabe == "ja",
                        Mitarbeiter.geburtsdatum.like(f"%-{datNow.strftime('%m-%d')}")
                    ).all()
            lstGeburtstageMitarbeiter = []
            for user in users:
                # Erstellen eines neuen Liveticker Objekts
                lstGeburtstageMitarbeiter.append(f"{user.vorname} {user.nachname}")
            strLivetickertext = f"Herzlichen Glückwunsch {', '.join(lstGeburtstageMitarbeiter)}"
            if len(lstGeburtstageMitarbeiter) > 0:
                booIsSet = False
                liveticker = db.session.query(LiveTicker).filter_by(livetickername=f"Geburtstage {datNow.strftime('%d.%m.%Y')}").first()
                if liveticker is not None:
                    log.info(f"Liveticker für heute ({datNow.strftime('%d.%m.%Y')} schon vorhanden.")
                    booIsSet = True
                else:
                    booIsSet = False
                if not booIsSet:
                    log.info(f"Liveticker für heute ({datNow.strftime('%d.%m.%Y')} noch nicht vorhanden, erstelle...")
                    new_ticker = LiveTicker(
                        PGID=0,
                        livetickername=f"Geburtstage {datNow.strftime('%d.%m.%Y')}",
                        text=strLivetickertext,
                        zeit_ab=datNow,
                        zeit_bis=datNow + timedelta(hours=23, minutes=59),
                        bearbMAID=0,
                        bearbZeit=db.func.current_timestamp()
                    )
                    db.session.add(new_ticker)
                    db.session.flush()
                    log.info(f"db.session.add für neuen Liveticker ausgeführt")
                    #clientgruppen = Clientgruppen.query.all()
                    #for clientgruppe in clientgruppen:
                    #    neueZuordnung = LivetickerZuClientgruppen(LID=new_ticker.LID, CGID=clientgruppe.CGID, bearbMAID=0,
                    #                                           bearbZeit=db.func.current_timestamp())
                    #    db.session.add(neueZuordnung)
                try:
                    log.info("Hole gestrigen Liveticker...")
                    old_liveticker = LiveTicker.query.filter_by(livetickername=f"Geburtstage {(datNow - timedelta(days=1)).strftime('%d.%m.%Y')}").first()
                    if old_liveticker is not None:
                        log.info(f"Lösche gestrigen ({(datNow - timedelta(days=1)).strftime('%d.%m.%Y')}) Liveticker...")
                        db.session.delete(old_liveticker)
                    else:
                        log.info(f"Keinen Liveticker für gestern ({(datNow - timedelta(days=1)).strftime('%d.%m.%Y')}) gefunden")
                except Exception as e:
                    log.error(f"Fehler beim Löschen des vorherigen Livetickers: {e}", exc_info=True)
                db.session.commit()
                log.info("Commit ausgeführt")
        except Exception as e:
            db.session.rollback()
            log.error(f"Fehler bei der Ausführung des Crons: {e}", exc_info=True)
        finally:
            db.session.remove()
            log.info("Job erfolgreich beendet!")


if __name__ == "__main__":
    pass
