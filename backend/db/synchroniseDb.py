import base64

import pandas as pd
import os
import inspect as pyinspect
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import DeclarativeMeta
from backend.db import models
import logging
log = logging.getLogger(__name__)

# TODO: lokale Datenbank vorher erstellen (im Docker (?)),
#  dafür mariadb konfigurieren und GRANT auf "projekt_db_user" ausführen


# Datenbank-Konfiguration aus Umgebungsvariablen laden
DB_USER = os.getenv('DB_USER', 'mediasystem')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'mediasystem_pw')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_NAME = os.getenv('DB_NAME', 'mediasystem')

# Remote DB (optional, falls noch benötigt für Sync)
REMOTE_DB_URL = os.getenv('REMOTE_DB_URL', f"mysql://{DB_USER}:{DB_PASSWORD}@remote_host/{DB_NAME}?charset=utf8")
LOCAL_DB_URL = os.getenv('DATABASE_URL', f"mysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}?charset=utf8")

# Root-Engine erstellen, um die Datenbank und Benutzer zu verwalten (nur falls lokal/direkt ausgeführt)
root_engine = create_engine(f'mysql://root@localhost/mysql')

# Funktion zur Erstellung der Datenbank und des Benutzers
def create_local_db_and_user():
    try:
        with root_engine.connect() as conn:
            conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}"))
            conn.execute(text(f"CREATE USER IF NOT EXISTS '{DB_USER}'@'%' IDENTIFIED BY '{DB_PASSWORD}'"))
            conn.execute(text(f"GRANT ALL PRIVILEGES ON {DB_NAME}.* TO '{DB_USER}'@'%'"))
            conn.execute(text("FLUSH PRIVILEGES"))
    except Exception as e:
        log.warning(f"Konnte lokale DB/User nicht via Root-Engine erstellen: {e}. Gehe davon aus, dass sie existiert.")


# Datenbank-Engines erstellen
remote_engine = create_engine(REMOTE_DB_URL)
local_engine = create_engine(LOCAL_DB_URL)

# Sessions erstellen
RemoteSession = sessionmaker(bind=remote_engine)
LocalSession = sessionmaker(bind=local_engine)
remote_session = RemoteSession()
local_session = LocalSession()


def get_tablenames(module):
    """Durchläuft alle Klassen aus models.py und gibt die __tablename__ Eigenschaften zurück."""
    tablenames = []
    for name, obj in pyinspect.getmembers(module):
        if pyinspect.isclass(obj) and isinstance(obj, DeclarativeMeta):
            if "Mitarbeiter" in str(obj):  # base.0003_00_main ignorieren
                continue
            tablename = getattr(obj, '__tablename__', None)
            if tablename:
                tablenames.append(tablename)
    return tablenames


def fetch_remote_data(table_name):
    """Alle Daten aus der Remote-Tabelle abrufen"""
    query = f'SELECT * FROM {table_name}'
    return pd.read_sql(query, remote_engine)


def table_exists(engine, table_name):
    """Überprüfen, ob die Tabelle existiert"""
    inspector = inspect(engine)
    return inspector.dialect.has_table(engine.connect(), table_name)


def create_local_table_from_remote_data(table_name, dataframe):
    """Lokale Tabelle basierend auf den Daten der Remote-Tabelle erstellen, falls sie nicht existiert"""
    if not table_exists(local_engine, table_name):
        dataframe.to_sql(table_name, local_engine, if_exists='fail', index=False)
    else:
        log.info(f"Tabelle '{table_name}' existiert bereits und wird nicht überschrieben.")


def sync_table_data(table_name):
    """Synchronisiere Daten von der Remote- zur lokalen Datenbank"""
    # Daten von der Remote-Datenbank abrufen
    log.info(f"Hole Daten von '{table_name}'...")
    remote_data = fetch_remote_data(table_name)

    # Lokale Tabelle erstellen und Daten einfügen
    log.info(f"Erstelle lokale Tabelle '{table_name}' und füge Daten ein...")
    create_local_table_from_remote_data(table_name, remote_data)

    log.info(f"Daten für Tabelle '{table_name}' synchronisiert.")


if __name__ == "__main__":
    # Alle Tabellennamen aus den Modellen abrufen
    tablenames = get_tablenames(models)
    for table_name in tablenames:
        sync_table_data(table_name)
    remote_session.close()
    local_session.close()
