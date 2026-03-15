import base64
import os
from datetime import timedelta
import dotenv
import logging
log = logging.getLogger(__name__)


class Config:
    try:
        found_dotenv = dotenv.find_dotenv(".env", usecwd=True)
        dotenv.load_dotenv(found_dotenv)
    except OSError:
        dotenv_path = os.path.join(os.path.dirname(__file__), ".env")
        dotenv.load_dotenv(dotenv_path)
    except Exception as e:
        log.error(f"Fehler in der Config .env: {e}")

    SECRET_KEY = os.getenv("SECRET_KEY") or "0c0ac4aa06826ab7ca9eea84a309f045"

    PERMANENT_SESSION_LIFETIME = timedelta(days=1)
    #SESSION_COOKIE_SAMESITE = "None"
    #SESSION_COOKIE_SECURE = False  # TODO: für https auf True

    base_dir = os.path.dirname(os.path.abspath(__file__))
    UPLOAD_FOLDER = os.path.join(base_dir, "uploads")
    #UPLOAD_FOLDER_AKTUELLER_STAND = os.path.join(base_dir, "aktuellerStand_incoming")
    # Konfiguration via Umgebungsvariablen
    DB_USER = os.getenv('DB_USER', 'mediasystem')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'mediasystem_pw')
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_NAME = os.getenv('DB_NAME', 'mediasystem')

    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', f"mysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}?charset=utf8")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TEST = False

    # davon Admins: Anwendungsentwickler, Anwendungsentwicklerin, Teamleiterin Anwendungsentwicklung,
    # Azubi Anwendungsentwicklung
    ADMINFUNKTIONSIDS = [60, 61, 154, 155]  # 159

    DICERLAUBTEDATEIFORMATE = {"bild": ["jpg", "jpeg", "png"],
                               "video": ["mp4"],
                               "html": ["ordner"],
                               "pdf": ["pdf"]}
    # vnd.oasis.opendocument.spreadsheet = ods
    MAX_FILE_SIZE = 128 * 1024 * 1024  # 128 MB

    misc_db_user = base64.b64decode("=").decode("utf-8")
    mis_db_password = base64.b64decode("=").decode("utf-8")


    #SQLALCHEMY_BINDS = {
    #    "milchstrasse_local": f"mysql://{misc_db_user}:{mis_db_password}@192.168.0.80/mediapcs?charset=utf8",
     #   "projekt_db": f"mysql://{projekt_db_user}:{projekt_db_password}@sonne..corp/...?charset=utf8"
    #}


