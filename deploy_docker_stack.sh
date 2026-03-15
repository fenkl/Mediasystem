#!/bin/bash

# Konfiguration
REGISTRY="local"
STACK_NAME="mediasystem"
SECRET_NAME="flask_secret_key"
TAG="latest"

# Argumente auswerten
DO_LOCAL_DEPLOY=true
DO_PUSH=false

if [ $# -eq 0 ]; then
    echo "--- Kein Argument übergeben -> führe Build & Push aus. ---"
elif [ "$1" = "local" ]; then
    DO_LOCAL_DEPLOY=true
    DO_PUSH=false
    echo "--- Argument 'local' erkannt -> Baue Images nur lokal und deploye Stack (KEIN Push). ---"
else
    echo "Unbekanntes Argument: $1"
    echo "Verwendung:"
    echo "  $0         # nur Build & Push"
    echo "  $0 local   # Build (ohne Push) + lokales Deployment"
    exit 1
fi

echo "### Starte Deployment Prozess für $STACK_NAME ###"

# --------------------------------------------------
# 1. Optional: Lokale Umgebung vorbereiten
# --------------------------------------------------
if [ "$DO_LOCAL_DEPLOY" = true ]; then
    # Prüfen ob Stack existiert und entfernen
    if docker stack ls --format '{{.Name}}' | grep -w -q "$STACK_NAME"; then
        echo "--- Alter Stack gefunden. Führe 'docker stack rm $STACK_NAME' aus... ---"
        docker stack rm "$STACK_NAME"

        echo "--- Warte auf vollständigen Abbau des Stacks... ---"
        while docker stack ls --format '{{.Name}}' | grep -w -q "$STACK_NAME"; do
            sleep 2
            echo -n "."
        done
        echo ""
        echo "--- Stack Eintrag entfernt. Warte kurz auf Container-Cleanup... ---"
        sleep 5
    else
        echo "--- Kein laufender Stack '$STACK_NAME' gefunden. Mache weiter. ---"
    fi

    # Aufräumen & alte Registry Images löschen
    echo "--- Prüfe auf alte Images von $REGISTRY ---"

    # außer .-debian
    OLD_IMAGES=$(docker images | grep "$REGISTRY" | grep -v ".-debian" | awk '{print $3}' | sort -u)

    if [ -n "$OLD_IMAGES" ]; then
        echo "--- Bereinige Container, die alte Images blockieren... ---"

        for img_id in $OLD_IMAGES; do
            blocking_containers=$(docker ps -a -q --filter ancestor="$img_id")

            if [ -n "$blocking_containers" ]; then
                echo "   -> Entferne Container für Image $img_id..."
                echo "$blocking_containers" | xargs -r docker rm -f
            fi
        done

        echo "--- Lösche alte $REGISTRY Images... ---"
        echo "$OLD_IMAGES" | xargs -r docker rmi -f
        echo "--- Registry Images gelöscht. ---"
    else
        echo "--- Keine alten Images von $REGISTRY gefunden. ---"
    fi

    echo "--- Führe allgemeines Docker Prune aus ---"
    docker image prune -a -f

    # Secret prüfen & erstellen
    if ! docker secret inspect "$SECRET_NAME" > /dev/null 2>&1; then
        echo "--- Erstelle Docker Secret: $SECRET_NAME ---"
        openssl rand -base64 32 | docker secret create "$SECRET_NAME" -
    else
        echo "--- Docker Secret $SECRET_NAME existiert bereits ---"
    fi
    # 2. Feste externe Secrets (Datenbanken, S3) prüfen
    REQUIRED_SECRETS=(
        "base_db_password"
        "misc_db_user"
        "misc_db_password"
        "projekt_db_user"
        "projekt_db_password"
        "s3_access_key"
        "s3_secret_key"
    )

    MISSING_SECRETS=false

    echo "--- Prüfe externe Secrets ---"
    for sec in "${REQUIRED_SECRETS[@]}"; do
        if ! docker secret inspect "$sec" > /dev/null 2>&1; then
            echo "❌ FEHLER: Docker Secret '$sec' fehlt im Swarm!"
            MISSING_SECRETS=true
        else
            echo "✅ Secret '$sec' gefunden."
        fi
    done

    # Wenn ein Secret fehlt, hart abbrechen!
    if [ "$MISSING_SECRETS" = true ]; then
        echo ""
        echo "🚨 ABBRUCH: Es fehlen notwendige Secrets im Docker Swarm."
        echo "Bitte verbinde dich mit dem Docker-Manager und lege die fehlenden Secrets manuell an."
        echo ""
        echo "Beispiel-Befehle:"
        echo "  printf 'KlartextPasswortBase' | docker secret create base_db_password -"
        echo "  printf 'mediapcuser' | docker secret create misc_db_user -"
        echo "  printf 'acckey' | docker secret create s3_access_key -"
        echo ""
        echo "Führe das Deployment-Skript danach erneut aus."
        exit 1
    fi


fi

# --------------------------------------------------
# 2. Build (& optional Push)
# --------------------------------------------------
echo "--- Starte parallelen Build Prozess ---"
sleep 1

# Frontend
(
    echo "[Frontend] Build gestartet..."
    if docker build -f frontend/Dockerfile -t "$REGISTRY/mediasystem-frontend:$TAG" . --no-cache; then

        if [ "$DO_PUSH" = true ]; then
            echo "[Frontend] Build fertig. Starte Push..."
            if docker push "$REGISTRY/mediasystem-frontend:$TAG"; then
                echo "[Frontend] ✅ Build & Push erfolgreich."
            else
                echo "[Frontend] ❌ Fehler beim Push."
                exit 1
            fi
        else
            echo "[Frontend] ✅ Build erfolgreich (Push übersprungen)."
        fi
    else
        echo "[Frontend] ❌ Fehler beim Build."
        exit 1
    fi
) &
PID_FRONTEND=$!

# Backend
(
    echo "[Backend] Build gestartet..."
    if docker build -f backend/Dockerfile -t "$REGISTRY/mediasystem-backend:$TAG" . --no-cache; then

        if [ "$DO_PUSH" = true ]; then
            echo "[Backend] Build fertig. Starte Push..."
            if docker push "$REGISTRY/mediasystem-backend:$TAG"; then
                echo "[Backend] ✅ Build & Push erfolgreich."
            else
                echo "[Backend] ❌ Fehler beim Push."
                exit 1
            fi
        else
            echo "[Backend] ✅ Build erfolgreich (Push übersprungen)."
        fi
    else
        echo "[Backend] ❌ Fehler beim Build."
        exit 1
    fi
) &
PID_BACKEND=$!

# Auf beide Prozesse warten
wait $PID_FRONTEND
EXIT_FRONTEND=$?
wait $PID_BACKEND
EXIT_BACKEND=$?

if [ $EXIT_FRONTEND -ne 0 ] || [ $EXIT_BACKEND -ne 0 ]; then
    echo "### ABBRUCH: Einer der Build-Prozesse ist fehlgeschlagen. ###"
    exit 1
fi

if [ "$DO_PUSH" = true ]; then
    echo "--- Alle Images erfolgreich gebaut und gepusht ---"
else
    echo "--- Alle Images erfolgreich lokal gebaut ---"
fi

# --------------------------------------------------
# 3. Nur mit Argument 'local' auch lokal deployen
# --------------------------------------------------
if [ "$DO_LOCAL_DEPLOY" = true ]; then
    if ! docker info --format '{{.Swarm.LocalNodeState}}' | grep -q "active"; then
        echo "Swarm ist nicht aktiv -> Initialisiere Swarm..."
        docker swarm init
    fi

    echo "--- Deploye Stack: $STACK_NAME ---"
    docker stack deploy -c docker-stack.yml "$STACK_NAME"
    #docker stack deploy -c docker-stack-test.yml "$STACK_NAME"

    echo "--- Warte kurz auf Service-Start... ---"
    sleep 3
    docker stack ps "$STACK_NAME" --no-trunc

    echo "Stack lokal deployed."
else
    echo "--- Kein lokales Deployment ausgeführt. ---"
fi

# --------------------------------------------------
# 4. Hinweis für Docker-Manager
# --------------------------------------------------
if [ "$DO_PUSH" = true ]; then
    echo ""
    echo "Zum Deployen auf dockerhub aufm docker-manager per ssh verbinden, root werden und cmd ausführen:"
    echo "docker stack deploy --with-registry-auth --resolve-image always -c docker-stack-mediasystem.yml mediasystem-web"
fi
