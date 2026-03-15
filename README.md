# MediaSystem Web

MediaSystem Web ist ein webbasiertes Medienmanagement- und Anzeigesystem. Es zeichnet sich durch eine saubere Trennung zwischen Backend (Python/Flask) und Frontend (Vite/Bootstrap) aus.

> **Hinweis:** Detaillierte Informationen zur Architektur, dem Nginx-Routing und dem produktiven Deployment via Docker Swarm findest du in unserer [guide.md](guide.md).

## Lokale Entwicklung

### Voraussetzungen
- **Python 3.11** (mit `pip`)
- **Node.js 20+** (mit `npm`)

### Voraussetzungen
- **Python 3.11** (mit `pip`)
- **Node.js 20+** (mit `npm`)
- Optional: **Docker** für Container-Tests

### Installation & Setup

1. **Backend vorbereiten**:
   ```bash
   # Im Wurzelverzeichnis
   pip install -r backend/requirements.txt
   ```
   *Wichtige Pakete:* Flask, SQLAlchemy, Pydantic-settings, APScheduler, Pillow, OpenCV, Boto3 (S3), Gevent/Gunicorn.

2. **Frontend vorbereiten**:
   ```bash
   cd frontend
   npm install
   ```

3. **Konfiguration**:
   Erstelle eine `.env` Datei im Wurzelverzeichnis. Benötigte Variablen:
   - `SECRET_KEY`, `BASE_DB_USER`, `BASE_DB_PASSWORD`, `BASE_DB_HOST`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`.

### Ausführung

- **Backend starten**:
  ```bash
  python run.py -vlt  # verbose, log_to_stdout, test_mode
  ```
  Das Backend läuft standardmäßig auf Port **5001**.

- **Frontend starten**:
  ```bash
  cd frontend
  npm run dev
  ```
  Das Frontend läuft standardmäßig auf Port **5173**.

- **Tests ausführen**:
  ```bash
  python -m pytest tests/
  ```

## Docker & Deployment

### Build der Images
Das Projekt verwendet separate Dockerfiles für Backend und Frontend.

```bash
# Backend Build
docker build -t mediasystem-backend:latest -f backend/Dockerfile .

# Frontend Build
docker build -t mediasystem-frontend:latest -f frontend/Dockerfile .
```

### Deployment via Docker Stack
Das Deployment erfolgt in der Regel über Docker Swarm.

```bash
docker stack deploy -c docker-stack.yml mediasystem-web
```

### Wichtige Hinweise zum Deployment
- **Zentraler Einstiegspunkt**: Der Frontend-Container (Nginx) ist nach außen auf Port **26015** erreichbar.
- **API-Routing**: Alle Anfragen an `/api/` werden intern von Nginx an den Backend-Service weitergeleitet.
- **Secrets**: Sensible Daten (Passwörter, Keys) werden über Docker Secrets verwaltet.
- **Scheduler**: Ein separater Service (`scheduler`) führt Hintergrundaufgaben aus.
