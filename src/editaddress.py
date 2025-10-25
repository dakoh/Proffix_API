'''
Updates one or more values from the wanted address in Proffix.
Uses centralized session management and sends a Kafka event upon successful update.
'''
import os
import logging
import json
import requests
import sys

# Import der zentralen Module
from proffix_session import perform_proffix_request
from kafka_producer import send_event 

LOGLEVEL = os.environ.get('LOG_LEVEL', logging.INFO)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s %(message)s',
    level=LOGLEVEL,
    datefmt='%d.%m.%Y %H:%M:%S')

# SWISS_PROFIX Logik wird beibehalten, da sie die Payload beeinflusst.
SWISS_PROFIX = os.environ.get('SWISS_PROFIX', 'FALSE')

# Proffix API Konfiguration wird nun zentral im session_manager gehandhabt.

def editaddress(message):
    """
    Aktualisiert eine Adresse in Proffix mithilfe eines PATCH-Requests.
    Löst ein Kafka-Event aus, wenn die Adresse erfolgreich aktualisiert wurde.

    Args:
        message (dict): Enthält die Proffix addressid und die Custaddress-Daten.

    Returns:
        int: HTTP Status Code 200 bei Erfolg.
    """

    # 1. Daten-Extraktion und Validierung
    custaddress = message.get('custaddress', {})
    address_id = message.get('addressid')

    if not address_id:
        raise ValueError("Missing 'addressid' in message.")
    if not custaddress:
        raise ValueError("Missing 'custaddress' data in message.")

    # Die benötigten Codes/Werte werden direkt aus der Nachricht extrahiert.
    condition_nr = custaddress.get('conditioncode')
    tax_nr = custaddress.get('taxcode')
    singleletter = custaddress.get('language') 
    
    # 2. Proffix PATCH Payload erstellen
    payload = {
        # Nur Felder, die aktualisiert werden sollen, sind hier aufgeführt
        "Name": custaddress.get('companyname'),
        "Strasse": custaddress.get('street'),
        "HausNr": custaddress.get('housenumber'),
        "PLZ": custaddress.get('zip'),
        "Ort": custaddress.get('city'),
        "Land": {
            "LandNr": custaddress.get('countrycode')
        },
        "DebitorenWaehrung": {
            "WaehrungNr": custaddress.get('currencycode')
        }
    }
    
    # 3. Logik für Nicht-Swiss-Proffix-Setup (passt die Payload an)
    if SWISS_PROFIX.upper() == 'FALSE':
        if singleletter:
            payload["Sprache"] = {
                "SpracheNr": singleletter
            }
        if condition_nr:
            payload["DebitorenKondition"] = {
                "KonditionNr": condition_nr
            }
        if tax_nr:
            payload["DebitorenSteuercode"] = { "SteuercodeNr": tax_nr } 
    
    # E-Mail-Feld hinzufügen, falls vorhanden (wichtig: Proffix-Feldname ist 'EMail')
    if custaddress.get('email'):
        payload["EMail"] = custaddress['email']
        
    logging.debug(f"Proffix PATCH payload for {address_id}: {payload}")

    # 4. Proffix API Call (PATCH)
    endpoint = f"ADR/Adresse/{address_id}"
    
    try:
        response = perform_proffix_request('PATCH', endpoint, json_data=payload)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to patch address {address_id} in Proffix: {e}")

    # 5. Ergebnis prüfen
    if response.status_code != 204:
        # Bei Fehlern (z.B. ungültiger Steuercode) geben wir eine klare Runtime-Exception zurück
        logging.error(f'Proffix API call "PATCH address" failed! Status: {response.status_code}, Response: {response.text}')
        raise RuntimeError(f"Proffix Error updating address {address_id}: {response.text}")

    logging.info(f'Proffix API call "PATCH address" for {address_id} succeeded (Status 204)!')
    
    # 6. Kafka Integration (Asynchrone Benachrichtigung)
    send_event('PROFFIX_ADDRESS_UPDATED', {
        'address_id': address_id,
        'companyname': custaddress.get('companyname'),
        'updated_by': custaddress.get('userName', 'system')
    })

    return 200