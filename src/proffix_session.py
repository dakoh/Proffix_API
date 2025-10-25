# src/proffix_session.py

import os
import requests
import logging
import json
import hashlib
from requests.exceptions import JSONDecodeError, RequestException # Import für robusteres Error-Handling

# --- 1. Konfiguration der Umgebungsvariablen laden und bedingte Logik anwenden ---

# Konfiguration des Loggings
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(level=LOG_LEVEL)

# Basiskonfiguration laden
URL_PROFFIX = os.getenv("URL_PROFFIX")
API_USER = os.getenv("API_USER")
API_PASS = os.getenv("API_PASS")

# PROFFIX_TEST_MODE Flag laden und konvertieren
PROFFIX_TEST_MODE = os.getenv("PROFFIX_TEST_MODE", "false").lower() == "true"

# MODULE_CHECK Flag laden und konvertieren
MODULE_CHECK_ENABLED = os.getenv("MODULE_CHECK", "false").lower() == "true"

# Bedingte Datenbank (API_DB) setzen
if PROFFIX_TEST_MODE:
    API_DB = "TESTAG"
    logging.warning(f"TEST-MODUS (Live-Check) ist aktiv. Verwende Datenbank: {API_DB}")
else:
    API_DB = "PXIOMARKET"
    logging.info(f"LIVE-MODUS ist aktiv. Verwende Datenbank: {API_DB}")

# Globales Session-Token
SESSION_TOKEN = None

# --- 2. Interne Login-Funktion ---

def _login_proffix():
    """
    Versucht, sich bei der Proffix-API anzumelden.
    """
    login_endpoint = "PRO/Login"
    login_url = f"{URL_PROFFIX}/{login_endpoint}"
    
    # Hashing des API_PASS in SHA256 (gemäss API-Spezifikation)
    if API_PASS:
        hashed_password = hashlib.sha256(API_PASS.encode('utf-8')).hexdigest().upper()
    else:
        hashed_password = "" 
        
    # Korrekter Payload: 'Benutzer' und verschachtelte 'Datenbank'
    payload = {
        "Benutzer": API_USER,
        "Passwort": hashed_password,
        "Datenbank": {
            "Name": API_DB
        }
    }

    # Modul-Check Logik
    if MODULE_CHECK_ENABLED:
        payload["Module"] = ["ADR", "DEB","FIB"]
        logging.debug(f"Füge Module zum Login-Payload hinzu: {payload['Module']}")

    # Logging für Debugging
    debug_payload = payload.copy()
    if 'Passwort' in debug_payload:
        debug_payload['Passwort'] = '*** SHA256 MASKIERT ***'
    logging.debug(f"Proffix Login Versuch mit Payload: {debug_payload}")

    try:
        response = requests.post(
            login_url, 
            json=payload, 
            headers={'Content-Type': 'application/json'}, 
            timeout=15
        )
        
        # Prüfung auf erfolgreiche Statuscodes (200 OK, 201 Created)
        if response.status_code in (200, 201):
            try:
                # Versuchen Sie das Parsen und fangen Sie JSONDecodeError ab
                data = response.json()
                
                if 'SessionId' in data:
                    logging.info(f"Proffix Login erfolgreich für DB: {API_DB}. Statuscode war {response.status_code}")
                    return data['SessionId']
                else:
                    error_msg = f"Keine SessionId im Response erhalten. Antwort: {data}"
                    logging.error(f"Proffix Login fehlgeschlagen: {error_msg}")
                    raise RuntimeError(f"Proffix Login fehlgeschlagen: {error_msg}")
            
            except JSONDecodeError:
                error_msg = f"Erfolgreicher HTTP Status ({response.status_code}), aber ungültige/leere JSON-Antwort. Response Text: {response.text[:100]}..."
                logging.error(error_msg)
                raise RuntimeError(f"Proffix Login fehlgeschlagen: {error_msg}")
            
        # Prüfung auf Fehler-Statuscodes (4xx, 5xx)
        else:
            # Versuchen, den Fehler als JSON zu parsen, falls der Server ihn liefert.
            try:
                error_text = response.json()
            except JSONDecodeError:
                error_text = response.text
                
            error_msg = f"HTTP {response.status_code} Status: {error_text}"
            logging.error(f"Fehler bei der Verbindung/Login zur Proffix API ({login_url}): {error_msg}")
            raise RuntimeError(f"Proffix Login fehlgeschlagen: {error_msg}") 
            
    except RequestException as e:
        error_msg = str(e)
        logging.error(f"Verbindungsfehler zur Proffix API ({login_url}): {error_msg}")
        raise RuntimeError(f"Verbindungsfehler zur Proffix API: {error_msg}")
    except Exception as e:
        error_msg = str(e)
        logging.error(f"Unerwarteter Fehler beim Proffix Login: {error_msg}")
        raise RuntimeError(f"Unerwarteter Fehler beim Login-Prozess: {error_msg}")

# --- 3. Haupt-Request-Funktion ---

def perform_proffix_request(method: str, endpoint: str, json_data: dict = None, params: dict = None):
    """
    Führt einen Proffix API Request aus. LÄUFT IMMER LIVE (gegen TESTAG oder PXIOMARKET).
    Gibt das requests.Response-Objekt zurück.
    """
    global SESSION_TOKEN

    # 1. Login-Check und Aktualisierung 
    if SESSION_TOKEN is None:
        SESSION_TOKEN = _login_proffix() 
        
    if SESSION_TOKEN is None:
        raise RuntimeError("Session Token konnte nicht abgerufen werden.")

    # 2. Echte API-Anfrage (mit requests)
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'PxApi {SESSION_TOKEN}'
    }
    request_url = f"{URL_PROFFIX}/{endpoint}"
    
    try:
        response = requests.request(
            method, 
            request_url, 
            headers=headers, 
            json=json_data, 
            params=params, 
            timeout=30
        )
        # Wirft eine Ausnahme bei 4xx/5xx Fehlern
        response.raise_for_status() 
        
        # Im Live-Modus geben wir das requests.Response-Objekt zurück.
        return response 
    
    except RequestException as e:
        error_msg = str(e)
        logging.error(f"Fehler beim Request an {endpoint}: {error_msg}")
        raise RuntimeError(f"Proffix Request Fehler an {endpoint}: {error_msg}")