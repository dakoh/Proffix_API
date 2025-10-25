'''
Provides a paginated and filtered list of all customer addresses directly from Proffix.
The original DB sync logic has been completely removed.
'''
import os
import logging
import json
import sys
import requests

# Import der zentralen Module
from proffix_session import perform_proffix_request
# Kafka ist für reine Leseoperationen in der Regel nicht erforderlich
# from kafka_producer import send_event 

LOGLEVEL = os.environ.get('LOG_LEVEL', logging.INFO)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s %(message)s',
    level=LOGLEVEL,
    datefmt='%d.%m.%Y %H:%M:%S')

# DATENBANK-VARIABLEN wurden entfernt!

def get_paginated_addresses(pagenr, limit, filter_query=None):
    """
    Ruft Adressen aus Proffix mit Paginierung und optionalem Filter ab.
    Ersetzt die alte, synchrone Importlogik.
    
    Args:
        pagenr (int): Die gewünschte Seitennummer (beginnt bei 1).
        limit (int): Die maximale Anzahl von Adressen pro Seite.
        filter_query (str, optional): Ein Proffix-Filter-String (z.B. "Name=='Muster AG'").

    Returns:
        dict: Ein Dictionary mit den Adressdaten und Metadaten (optional: Gesamtanzahl).
    """

    if pagenr < 1:
        pagenr = 1
    if limit < 1:
        limit = 50 # Standardlimit setzen

    offset = (pagenr - 1) * limit
    
    # 1. Parameter für den GET-Request vorbereiten
    params = {
        'offset': offset,
        'limit': limit,
        # Nur Adressen der Gruppe 'KUND' (Kunden) abrufen, wie im Originalcode
        'filter': "Adressgruppen@='KUND'" 
    }
    
    if filter_query:
        # Fügt den benutzerdefinierten Filter hinzu
        params['filter'] = f"{params['filter']}, {filter_query}"
    
    logging.info(f"Fetching addresses from Proffix: Page {pagenr}, Limit {limit}")

    # 2. Proffix API Call (GET)
    try:
        # Wir fordern nicht die gesamte Adress-Sammlung an, sondern nur die gewünschte Seite
        response = perform_proffix_request('GET', 'ADR/Adresse', params=params)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to fetch addresses from Proffix: {e}")

    # 3. Ergebnis prüfen
    if response.status_code != 200:
        logging.error(f'Proffix API call "GET addresses" failed! Status: {response.status_code}, Response: {response.text}')
        raise RuntimeError(f"Proffix Error fetching addresses: {response.text}")
    
    # Optional: Abfragen der Gesamtanzahl für die Paginierung (ein separater Proffix-Call)
    # response_count = perform_proffix_request('GET', 'ADR/Adresse', params={'count': True, 'filter': params['filter']})
    # total_count = int(response_count.headers.get('Total-Count', 0))

    addresses = response.json()
    
    logging.info(f"Successfully fetched {len(addresses)} addresses.")

    # 4. Rückgabe der strukturierten Daten
    return {
        "page_number": pagenr,
        "page_size": limit,
        "addresses": addresses,
        # "total_count": total_count # Kann implementiert werden, um die DB-Funktion zu ersetzen
    }

# Die Funktion wird umbenannt, um ihre neue Rolle widerzuspiegeln.
# Wir behalten den alten Namen 'import_address' als Alias oder entfernen ihn ganz, 
# um Konsistenz zu schaffen.
# def import_address():
#     return get_paginated_addresses(pagenr=1, limit=5000)