#!/bin/bash
set -e

# INSTALLATION: Fügen Sie 'netcat-openbsd' oder 'netcat' zu Ihrer requirements.txt hinzu,
# ODER installieren Sie es direkt im Dockerfile, da wir es hier benötigen.
# Der Python-Basis-Container (slim) enthält nc standardmäßig oft nicht.

# WARNUNG: Wenn der Container abstürzt, weil 'nc' nicht gefunden wird,
# müssen Sie 'RUN apt-get update && apt-get install -y netcat' in Ihr Dockerfile einfügen.

echo "Warte, bis Kafka unter kafka:29092 erreichbar ist..."

# Prüft den Port 29092 auf dem Host 'kafka'
while ! nc -z kafka 29092; do   
  sleep 1
done

echo "Kafka ist bereit. Starte Uvicorn..."

# Starten Sie Ihre Anwendung mit dem korrigierten Befehl
exec python -m uvicorn src.main:app --host 0.0.0.0 --port 8000