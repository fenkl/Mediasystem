from backend.core.logging import setup_logging
import logging
import os
from datetime import timedelta
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# 1. Dynamischen, absoluten Pfad zur .env Datei berechnen
# __file__ ist config.py. Wir gehen 2 Ebenen hoch (core -> backend -> root)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENV_FILE_PATH = os.path.join(BASE_DIR, ".env")

# 2. Secrets-Dir nur setzen, wenn wir wirklich im Docker-Container sind
SECRETS_DIR = "/run/secrets" if os.path.exists("/run/secrets") else None

class Config:
    """Singleton-Klasse für Konfigurationsverwaltung."""
    _instance = None
    _initialized = False

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(Config, cls).__new__(cls, *args, **kwargs)
            # Standardwerte setzen
            cls._instance.LOG_NAME = "mediasystem_web"
            cls._instance.LOGGER = None
            cls._instance.TEST_MODE = False
            cls._instance.DEV_MODE = False
            cls._instance.LOG_LEVEL = "INFO"
            cls._instance.LOG_TO_STDOUT = False
            cls._instance.LOGGER_SEND_MAIL = False
            cls._instance.IS_DOCKER = False
        return cls._instance

    def __init__(self):
        if not self._initialized:  # Verhindert erneutes Zurücksetzen
            self._initialized = True

    def get_log_name(self):
        """Holt LOG_NAMEN"""
        return self.LOG_NAME

    def set_log_name(self, name):
        """Setzt LOG_NAMEN für Config"""
        self.LOG_NAME = name

    def enable_test_mode(self, recreate_logger=False):
        """Aktiviert den Testmodus."""
        self.TEST_MODE = True
        if self.LOGGER:
            self.LOGGER.info("[Config] Testmodus aktiviert.")
        if recreate_logger:
            self.recreate_logger()

    def disable_test_mode(self, recreate_logger=False):
        """Deaktiviert den Testmodus."""
        self.TEST_MODE = False
        if self.LOGGER:
            self.LOGGER.info("[Config] Testmodus deaktiviert.")
        if recreate_logger:
            self.recreate_logger()

    def get_test_mode(self):
        return self.TEST_MODE

    def enable_debug_mode(self, recreate_logger=False):
        """Aktiviert den Debugmodus."""
        self.LOG_LEVEL = "DEBUG"
        if self.LOGGER:
            self.LOGGER.info("[Config] Testmodus aktiviert.")
        if recreate_logger:
            self.recreate_logger()

    def disable_debug_mode(self, recreate_logger=False):
        """Deaktiviert den Debugmodus."""
        self.LOG_LEVEL = "INFO"
        if self.LOGGER:
            self.LOGGER.info("[Config] Testmodus aktiviert.")
        if recreate_logger:
            self.recreate_logger()

    def enable_dev_mode(self):
        """Aktiviert den Devmodus."""
        self.DEV_MODE = True
        if self.LOGGER:
            self.LOGGER.info("[Config] Devmodus aktiviert.")

    def disable_dev_mode(self):
        """Deaktiviert den Devmodus."""
        self.DEV_MODE = False
        if self.LOGGER:
            self.LOGGER.info("[Config] Devmodus deaktiviert.")

    def enable_log_to_stdout(self, recreate_logger=False):
        """Aktiviert Log nach stdout."""
        self.LOG_TO_STDOUT = True
        if self.LOGGER:
            self.LOGGER.info("[Config] LOG_TO_STDOUT aktiviert.")
        if recreate_logger:
            self.recreate_logger()

    def disable_log_to_stdout(self, recreate_logger=False):
        """Deaktiviert Log nach stdout."""
        self.LOG_TO_STDOUT = False
        if self.LOGGER:
            self.LOGGER.info("[Config] LOG_TO_STDOUT deaktiviert.")
        if recreate_logger:
            self.recreate_logger()

    def enable_logger_send_mail(self):
        self.LOGGER_SEND_MAIL = True
        if self.LOGGER:
            self.LOGGER.info("LOGGER SEND MAIL aktiviert.")

    def disable_logger_send_mail(self):
        self.LOGGER_SEND_MAIL = False
        if self.LOGGER:
            self.LOGGER.info("LOGGER SEND MAIL deaktiviert.")


    def create_logger(self):
        """Erstellt self.LOGGER"""
        self.LOGGER = setup_logging(
            log_to_stdout=self.LOG_TO_STDOUT, log_level=self.LOG_LEVEL,
            logger_name=self.LOG_NAME,
            overwrite_old_logger_name=True,
            test_mode=self.TEST_MODE,
            send_mail=self.LOGGER_SEND_MAIL
        )

    def recreate_logger(self):
        """Erstellt self.LOGGER neu"""
        self.create_logger()
        if self.LOGGER:
            self.LOGGER.debug("Logger neu instanziiert")

    def get_logger(self) -> logging.Logger:
        """
        Gibt den konfigurierten Logger zurück.
        Falls der Logger noch nicht existiert (z.B. bei frühen Imports),
        wird er hier mit Fallback-Werten sicher instanziiert.
        """
        #print("--- [DEBUG] get_logger() wurde aufgerufen! ---", flush=True)

        if self.LOGGER is None:
            print(f"Logger ist gerade NONE! Logger-Obj: {self.LOGGER}, Loggername: {self.LOG_NAME}", flush=True)
            import traceback
            traceback.print_stack()
            #  Wenn wir im Docker sind (was an diesem Punkt oft noch nicht in self.IS_DOCKER steht),
            #  erzwingen wir Stdout als Fallback. Wenn /dev/log nicht existiert, ist es meist Docker.
            if not os.path.exists("/dev/log") or self.is_docker():
                self.LOG_TO_STDOUT = True
            self.create_logger()
        return self.LOGGER

    def enable_docker(self):
        self.IS_DOCKER = True

    def disable_docker(self):
        self.IS_DOCKER = False

    def is_docker(self):
        return self.IS_DOCKER

    def get_config_string(self) -> str:
        """
        Extrahiert alle relevanten Konfigurationsattribute und formatiert diese
        zu einem einzeiligen String.

        Filtert interne Attribute (beginnend mit '_'), Methoden und das
        Logger-Objekt selbst heraus, um eine saubere Übersicht der State-Variablen
        zu erhalten.

        Returns:
            str: Ein formatierten String im Format '[Config-State] KEY1=VAL1 | KEY2=VAL2'.
        """
        # Interne Attribute, Methoden und das Logger-Objekt filtern
        config_data = {
            k: v for k, v in self.__dict__.items()
            if not k.startswith("_") and not callable(v) and k != "LOGGER"
        }

        # Alphabetisch sortieren für konsistente Log-Ausgaben
        log_items = [f"{k}={v}" for k, v in sorted(config_data.items())]

        # Zu einem einzeiligen String für Syslog/Journald zusammenfügen
        return "[Config-State] " + " | ".join(log_items)

    def log_config(self) -> None:
        """
        Gibt die aktuellen Konfigurationseinstellungen kompakt aus.

        Nutzt primär den konfigurierten Logger (INFO-Level). Falls dieser
        noch nicht initialisiert wurde, erfolgt die Ausgabe via print().
        Ideal für die Darstellung in Systemd-Logs/Syslog ohne Zeilenumbrüche.
        """
        config_string = self.get_config_string()

        if self.LOGGER:
            self.LOGGER.info(config_string)
        else:
            print(config_string)


class EnvSettings(BaseSettings):
    FLASK_ENV: str = "production" # "developement"
    SECRET_KEY: str = Field(default="dev-key-bitte-aendern")

    # Datenbank base
    BASE_DB_USER: str = Field(default="Verwalterbase")
    BASE_DB_PASSWORD: str = Field(...)
    BASE_DB_HOST: str = Field(default="example.com")

    # Datenbank Misc (Milchstrasse)
    MISC_DB_USER: str = Field(...)
    MISC_DB_PASSWORD: str = Field(...)
    MISC_DB_HOST: str = Field(default="example.com")

    # Datenbank Projekt (0564)
    PROJEKT_DB_USER: str = Field(...)
    PROJEKT_DB_PASSWORD: str = Field(...)
    PROJEKT_DB_HOST: str = Field(default="example.com")

    # S3 Credentials
    S3_ACCESS_KEY: str = Field(...)
    S3_SECRET_KEY: str = Field(...)

    @field_validator("*", mode="before")
    @classmethod
    def strip_whitespace(cls, v):
        if isinstance(v, str):
            return v.strip()
        return v

    model_config = SettingsConfigDict(
        env_file=ENV_FILE_PATH,  # Lokaler Fallback
        env_file_encoding="utf-8",
        secrets_dir=SECRETS_DIR,  # Docker Swarm Secrets!
        case_sensitive=False,  # Erlaubt lowercase Secret-Dateien
        extra="ignore"
    )


# Globale Instanz: Lädt die Werte sofort!
try:
    env = EnvSettings()
except Exception as e:
    print(f"KRITISCHER FEHLER: Konnte Umgebungsvariablen/Secrets nicht laden: {e}", flush=True)
    # In Produktion wollen wir hier hart abbrechen, wenn Passwörter fehlen!
    raise


class FlaskConfig:
    ENV = env.FLASK_ENV
    IS_DEV = ENV == 'development'
    SECRET_KEY = env.SECRET_KEY

    PERMANENT_SESSION_LIFETIME = timedelta(days=1)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = not IS_DEV
    SESSION_COOKIE_SAMESITE = 'Lax'

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    BACKEND_DIR = os.path.dirname(BASE_DIR)
    APP_DIR = os.path.join(BASE_DIR, "")

    UPLOAD_FOLDER = os.path.join(BACKEND_DIR, "uploads")
    S3_TMP_FOLDER = os.path.join(BACKEND_DIR, "s3_tmp")
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(S3_TMP_FOLDER, exist_ok=True)

    SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{env.BASE_DB_USER}:{env.BASE_DB_PASSWORD}@{env.BASE_DB_HOST}/base?charset=utf8"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TEST = False

    ADMINFUNKTIONSIDS = [60, 61, 154, 159]
    DICERLAUBTEDATEIFORMATE = {"bild": ["jpg", "jpeg", "png"], "video": ["mp4"], "html": ["ordner"], "pdf": ["pdf"]}

    MAX_FILE_SIZE = 200 * 1024 * 1024
    MAX_CONTENT_LENGTH = 200 * 1024 * 1024

    SQLALCHEMY_BINDS = {
        "milchstrasse_local": f"mysql+pymysql://{env.MISC_DB_USER}:{env.MISC_DB_PASSWORD}@{env.MISC_DB_HOST}/mediapcs?charset=utf8",
        "projekt_db": f"mysql+pymysql://{env.PROJEKT_DB_USER}:{env.PROJEKT_DB_PASSWORD}@{env.PROJEKT_DB_HOST}/projekt_db_zser?charset=utf8"
    }
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 900 # Zeit in Sekunden
    }

    # S3
    STR_S3_ACCESS_KEY = env.S3_ACCESS_KEY
    STR_S3_SECRET_KEY = env.S3_SECRET_KEY

    ALLOWED_URLS = {"content..de", "www..de"}
    PROXY_PREFIX = "/api/mediapc/urlproxy?url="
