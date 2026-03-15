# Stage 1: Build
FROM node:20-slim AS build-stage

WORKDIR /app

# Dependencies installieren
COPY frontend/package*.json ./
RUN npm install

# Source kopieren und bauen
COPY frontend/ .
RUN npm run build

# Stage 2: Production
FROM nginx:stable-alpine

# Build-Ergebnisse von Stage 1 kopieren
# Hinweis: Laut nginx.frontend.conf liegen die Dateien unter /usr/share/nginx/html/src/... 
# Vite baut standardmäßig nach /dist. Wir müssen prüfen, wo die Dateien landen.
COPY --from=build-stage /app/dist /usr/share/nginx/html

# Nginx konfigurieren
COPY frontend/nginx.frontend.conf /etc/nginx/conf.d/default.conf

# Logs auf Docker-Output umleiten (in alpine oft schon Standard, aber sicherheitshalber)
RUN ln -sf /dev/stdout /var/log/nginx/access.log \
    && ln -sf /dev/stderr /var/log/nginx/error.log

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
