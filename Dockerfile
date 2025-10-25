# Wählen Sie eine geeignete Basis: Python 3.11 oder höher
FROM python:3.11-slim

# Setzen Sie das Arbeitsverzeichnis im Container
WORKDIR /app

# Kopieren der Abhängigkeitsdatei und Installation
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# INSTALLATION: Installiert Netcat (nc) für die Portprüfung im start.sh Skript
RUN apt-get update && apt-get install -y netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

# DEFINITIV: Setzt den src-Ordner als Modul-Quelle
ENV PYTHONPATH=/app/src

# Kopieren des Quellcodes in den Container
COPY src/ /app/src/

# Standard-Port für FastAPI/Uvicorn
EXPOSE 9500

# Setzen Sie die Umgebungsvariablen
ENV PYTHONUNBUFFERED 1
ENV LOG_LEVEL INFO

# NEUE, KORRIGIERTE LOGIK: Erstellt das Start-Skript
RUN echo '#!/bin/bash' > /usr/local/bin/start.sh \
    && echo 'set -e' >> /usr/local/bin/start.sh \
    && echo 'echo "Warte, bis Kafka unter kafka:29092 erreichbar ist..."' >> /usr/local/bin/start.sh \
    && echo 'while ! nc -z kafka 29092; do sleep 1; done' >> /usr/local/bin/start.sh \
    && echo 'echo "Kafka ist bereit. Starte Uvicorn..."' >> /usr/local/bin/start.sh \
    && echo 'exec python -m uvicorn src.main:app --host 0.0.0.0 --port 9500' >> /usr/local/bin/start.sh \
    && chmod +x /usr/local/bin/start.sh

# Der neue Startbefehl ruft das Skript auf
CMD ["/usr/local/bin/start.sh"]