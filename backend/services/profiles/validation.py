
import re
import requests
import logging
from flask import current_app
from backend.core.config import Config

config = Config()
log: logging.Logger = config.get_logger()


def validate_profile_element(profilelement: dict, maid: int) -> tuple[bool, str]:
    """
    Prüft, ob die übergebenen Daten für ein Profilelement gültig sind.
    Gibt ein Tuple zurück: (Erfolgsstatus als Bool, Fehlermeldung als String)
    """
    erlaubte_dateitypen = list(current_app.config["DICERLAUBTEDATEIFORMATE"].keys())
    erlaubte_dateitypen.append("url")

    dateityp = profilelement.get("dateityp")
    dauer_sekunden = profilelement.get("dauer_sekunden")
    url = profilelement.get("url")

    if dateityp not in erlaubte_dateitypen:
        log.warning(f"Unbekannter Dateityp ({dateityp}) von MAID {maid}")
        return False, f"Dateityp \"{dateityp}\" ist nicht erlaubt"

    if not isinstance(dauer_sekunden, int):
        log.warning(f"Ungültiger Typ für dauer_sekunden ({type(dauer_sekunden)}) von MAID {maid}")
        return False, "Anzeigedauer muss eine positive Zahl sein"

    if dauer_sekunden <= 0:
        log.warning(f"Ungültige Dauer ({dauer_sekunden}) von MAID {maid}")
        return False, "Anzeigedauer muss mindestens 1 sein"

    if dateityp == "url":
        try:
            if config.get_test_mode():
                log.info(f"Im Testmodus sind alle URLs erlaubt...{url}")
                return True, ""

            if not (url.startswith("http://") or url.startswith("https://")):
                log.info(f"MAID {maid} wollte {url} hinzufügen, Hinweis mit Url-Schema.")
                return False, "Bitte gib ein URL-Schema (http oder https) an."

            # Erlaubte URLs aus der Config prüfen
            allowed_urls = current_app.config.get("ALLOWED_URLS", [])
            
            # Falls Liste leer, alle erlauben (oder eine andere Logik)
            if not allowed_urls or any(domain in url for domain in allowed_urls):
                try:
                    response = requests.get(url, timeout=3)
                    if response.status_code != 200:
                        log.warning(f"URL ({url}) nicht erreichbar, MAID {maid}")
                        return False, f"{url} nicht erreichbar (Status: {response.status_code})!"
                    return True, ""
                except Exception as e:
                    log.error(f"Fehler beim URL-Request: {url}, {e}, MAID: {maid}")
                    return False, f"Fehler bei Request an {url}: {e}"
            else:
                log.warning(f"MAID {maid} wollte nicht erlaubte URL {url} hinzufügen")
                return False, f"URL {url} ist nicht freigegeben!"

        except Exception as e:
            log.error(f"Fehler beim URL-Request: {url}, {e}, MAID: {maid}", exc_info=True)
            return False, f"Fehler bei Request an {url}, {e}"

    return True, ""
