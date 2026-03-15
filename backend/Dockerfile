FROM python:3.11-slim-bookworm

# PIP_BREAK_SYSTEM_PACKAGES WICHTIG für Bookworm: Erlaubt pip-Installation systemweit (sonst Fehler wegen PEP 668)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_BREAK_SYSTEM_PACKAGES=1 \
    TZ=Europe/Berlin \
    LANG=de_DE.UTF-8

WORKDIR /app

# 1. System-Abhängigkeiten installieren
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libmagic1 \
    libgl1 \
    libglib2.0-0 \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    wget \
    nano \
    ca-certificates \
    tzdata \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m pip install --upgrade pip setuptools wheel

# NumPy zuerst fest installieren
RUN python3 -m pip install --no-cache-dir "numpy<2"

# 2. Python Dependencies
COPY backend/requirements.txt ./requirements.txt
RUN python3 -m pip install --no-cache-dir -r requirements.txt \
    && python3 -m pip install --no-cache-dir gunicorn

# 4. Code kopieren
COPY backend /app/backend
COPY run.py /app/run.py

EXPOSE 26015

# Healthcheck in docker-stack.yml
##HEALTHCHECK --interval=30s --timeout=30s --retries=3 \
# CMD curl -fsS http://localhost:26015/api/mediapc/health || exit 1

# Wir erstellen eine Datei wsgi.py, die die App-Factory aufruft.
# Das umgeht Probleme mit Gunicorn-Argumenten.
RUN printf "import sys\n\
import logging\n\
import time\n\
from backend.core.config import Config\n\
\n\
# 1. Config & Logger initialisieren (wie in run.py)\n\
global_logger_name = 'mediasystem_web'\n\
config = Config()\n\
config.set_log_name(name=global_logger_name)\n\
config.enable_log_to_stdout()\n\
config.enable_docker()\n\
config.enable_logger_send_mail()\n\
config.recreate_logger()\n\
log: logging.Logger = config.get_logger()\n\
log.info('Logger in wsgi bereit, gebe aktuelle Config aus...')\n\
config.log_config()\n\
log.info('Warte 3 Sekunden...')\n\
time.sleep(3)\n\
\n\
# 2. Jetzt erst die App laden (Logger ist nun bereit)\n\
log.info('Initialisiere APP...')\n\
from backend import create_app\n\
app = create_app()\n" > /app/wsgi.py

# Start mit Gunicorn ist in docker-stack.yml unter dem backendservice definiert
