from flask import Blueprint
import traceback

admin_bp = Blueprint('admin', __name__)

# Wir importieren die Module einzeln und sauber am Ende der Datei,
# damit der Blueprint vorher sicher definiert ist.
try:
    from . import stationsgruppen
    from . import profilgruppen
    from . import benutzer
    from . import berechtigungen
    from . import liveticker
except Exception as e:
    # Falls hier WIRKLICH noch ein Fehler tief im Code steckt, sehen wir ihn im Log!
    print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!", flush=True)
    print("FATALER FEHLER BEIM LADEN EINER ADMIN-ROUTE:", flush=True)
    traceback.print_exc()
    print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!", flush=True)
    raise e
