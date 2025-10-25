'''
Kafka Producer module for sending asynchronous events to a Kafka broker.
Used to notify other services (e.g., controlling-system) about data changes in Proffix.
'''
import os
import json
import logging
import sys
# WICHTIG: Import der gewählten Python-Kafka-Bibliothek
from kafka import KafkaProducer
from kafka.errors import KafkaError

# --- Konfiguration & Logging ---
LOGLEVEL = os.environ.get('LOG_LEVEL', logging.INFO)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s %(message)s',
    level=LOGLEVEL,
    datefmt='%d.%m.%Y %H:%M:%S')

# KORREKTUR 1: Anpassung des Variablennamens an die docker-compose.yml (KAFKA_HOST)
# KORREKTUR 2: Setzen des Docker-internen Hostnamens 'kafka:29092' als Standardwert/Fallback
KAFKA_BOOTSTRAP_SERVERS = os.environ.get('KAFKA_HOST', 'kafka:29092')
PRODUCER = None

# --- Initialisierung des Kafka Producers ---
try:
    # Die value_serializer Lambda-Funktion konvertiert das Python-Dictionary
    # in einen JSON-String und kodiert ihn als Bytes (utf-8), was Standard ist.
    PRODUCER = KafkaProducer(
        bootstrap_servers=[KAFKA_BOOTSTRAP_SERVERS], # Wichtig: Als Liste übergeben
        value_serializer=lambda v: json.dumps(v).encode('utf-8'),
        # Optional: Timeout für die Verbindung
        api_version=(0, 10, 1), 
        request_timeout_ms=5000 
    )
    logging.info(f"Kafka Producer successfully initialized for: {KAFKA_BOOTSTRAP_SERVERS}")
    
except Exception as e:
    logging.error(f"FATAL: Failed to initialize Kafka Producer. Events will be discarded. Error: {e}", exc_info=True)
    # Behält PRODUCER auf None, um in send_event() Fehler zu behandeln
    PRODUCER = None 


# --- Sende-Funktion ---
# Der Rest des Codes ist korrekt und muss nicht geändert werden.

def send_event(topic: str, payload: dict):
    """
    Sendet eine Payload als JSON-Nachricht an ein Kafka Topic.

    Args:
        topic (str): Das Ziel-Topic (z.B. 'PROFFIX_ADDRESS_UPDATED').
        payload (dict): Die Daten, die gesendet werden sollen.
    """
    if PRODUCER:
        try:
            # Sendeoperation ist asynchron (sendet im Hintergrund)
            future = PRODUCER.send(topic, value=payload)
            
            logging.debug(f"Successfully triggered Kafka event on topic: {topic}")
            
            # Stellt sicher, dass die Nachricht gesendet wurde, bevor der Prozess beendet wird
            PRODUCER.flush() 
            
        except KafkaError as e:
            logging.error(f"FATAL: Could not send Kafka event to topic {topic}. Kafka Error: {e}")
        except Exception as e:
            logging.error(f"FATAL: An unexpected error occurred while sending Kafka event: {e}")
    else:
        logging.warning(f"Kafka Producer not available. Event for topic {topic} discarded: {payload}")

# --- Test-Funktion (Optional, kann entfernt werden) ---
if __name__ == '__main__':
    logging.getLogger().setLevel(logging.DEBUG)
    print("Starte Kafka Producer Test...")
    
    # Simuliere Umgebungsvariable für Test
    # Wichtig: Wenn Sie hier lokal testen, muss kafka:29092 ggf. zu localhost:9092 werden,
    # es sei denn, Sie starten Kafka lokal auf Ihrem Host.
    # os.environ['KAFKA_HOST'] = 'localhost:9092' 
    
    test_topic = "TEST_TOPIC"
    test_payload = {"id": 1234, "message": "Proffix Test Event"}
    
    send_event(test_topic, test_payload)
    print("Test abgeschlossen.")