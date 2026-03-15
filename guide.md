---
### Architecture & Deployment Guide: MediaSystem Web

Dieser Guide richtet sich an Entwickler und Administratoren und beschreibt die interne Projektstruktur sowie den Deployment-Prozess via Docker.

---

### Projektstruktur

- **`backend/`**: Serverseitige Logik (Python 3.11, Flask).
    - `api/`: REST-API-Endpunkte (admin, auth, mediapc, etc.).
    - `core/`: Konfiguration (`config.py`), Datenbank-Erweiterungen (`extensions.py`), Logging und Konstanten.
    - `db/`: Datenbank-Modelle (SQLAlchemy) und Initialisierungs-Skripte.
    - `services/`: Geschäftslogik (Benutzer-, Mediapc-Service, Profile).
    - `integrations/`: Schnittstellen (S3-Storage, Medien-Konvertierung, Security-Scans).
    - `jobs/`: Hintergrundaufgaben und Zeitplanung (`scheduler.py`, `crons.py`).
    - `requirements.txt`: Python-Abhängigkeiten.
    - `Dockerfile`: Image-Definition für das Backend.

- **`frontend/`**: Clientseitiger Code (Node 20, Vite).
    - `src/`: Quellcode (Admin-Interface, Mediapc-Anzeige).
    - `public/`: Statische Assets wie Bilder, Gifs und Vendor-Bibliotheken (Bootstrap, jQuery).
    - `nginx.frontend.conf`: Konfiguration für den Nginx-Webserver (Reverse-Proxy für `/api/`).
    - `package.json`: Node-Abhängigkeiten und Scripts.
    - `Dockerfile`: Image-Definition für das Frontend.

- **Wurzelverzeichnis**:
    - `run.py`: Haupteinstiegspunkt für das Backend (lokal & Docker).
    - `docker-stack.yml`: Orchestrierung der Services (db, backend, scheduler, frontend).
    - `.env`: (Optional) Lokale Konfigurationsdatei für Umgebungsvariablen.

---

### Lokale Entwicklung

> **Hinweis:** Siehe README.md!

---

### Docker & Deployment

#### Build der Images
Das Projekt nutzt separate Dockerfiles für Backend und Frontend.
```bash
# Build Backend
docker build -t mediasystem-backend:latest -f backend/Dockerfile .

# Build Frontend
docker build -t mediasystem-frontend:latest -f frontend/Dockerfile .
```

#### Deployment via Docker Stack
Das Deployment erfolgt typischerweise über Docker Swarm mit der `docker-stack.yml`.
```bash
docker stack deploy -c docker-stack.yml mediasystem-web
```

#### Hinweise zur Docker-Nutzung
- **Reverse Proxy**: Der Frontend-Container (Nginx) ist der zentrale Einstiegspunkt und wird auf Port **26015** (Mapping von Host 26015 auf Container 80) nach außen freigegeben.
- **API-Routing**: Nginx leitet alle Anfragen unter `/api/` intern an den Backend-Service weiter (`proxy_pass http://backend:26015/api/;`).
- **Secrets**: Passwörter und sensitive Daten werden im Stack über Docker Secrets verwaltet (siehe `secrets` Sektion in `docker-stack.yml`).
- **Gunicorn**: Im Docker-Container wird das Backend via Gunicorn (`wsgi:app`) gestartet, um produktive Anforderungen (Workers, Threads) zu erfüllen.
- **Scheduler**: Ein separater Service nutzt das gleiche Backend-Image, um Hintergrundaufgaben (`backend.jobs.scheduler`) auszuführen.
