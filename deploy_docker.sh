#!/bin/bash

# Docker Container stoppen und entfernen
docker stop mediasystem_web
docker rm mediasystem_web
docker rmi mediasystem_web:main

# Startzeit erfassen
start=$(date +%s)
git -c /home/./mediasystem_web pull

# Docker Build ausführen
docker build --no-cache -t mediasystem_web:main /home/./564_1736_mediasystem-web

# Docker Container starten
docker run -d -p 26015:26015 --name mediasystem_web mediasystem_web:main

# Endzeit erfassen
end=$(date +%s)

# Dauer berechnen und ausgeben
duration=$((end - start))
echo "Dauer des Build- und Run-Prozesses: $duration Sekunden"
