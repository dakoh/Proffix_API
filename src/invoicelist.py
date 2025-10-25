'''
Central module for invoice and booking queries in Proffix, replacing
the DB-dependent 'pagination' function with direct Proffix API calls.
'''
import os
import logging
import json
import sys
import requests

# Import der zentralen Module
from proffix_session import perform_proffix_request

LOGLEVEL = os.environ.get('LOG_LEVEL', logging.INFO)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s %(message)s',
    level=LOGLEVEL,
    datefmt='%d.%m.%Y %H:%M:%S')


def get_bookings(pagenr: int, limit: int, column: str, search_input: str, sorting: str = 'desc'):
    """
    Ruft Debitoren-Buchungen (Rechnungen, Gutschriften) aus Proffix ab.
    Ersetzt die alte, DB-abhängige 'pagination' und die 'search' Funktion.

    Args:
        pagenr (int): Die gewünschte Seitennummer (beginnt bei 1).
        limit (int): Die maximale Anzahl von Buchungen pro Seite.
        column (str): Proffix-Spalte für den Filter (z.B. 'Belegnummer').
        search_input (str): Der Wert für den Filter.
        sorting (str): Sortierrichtung ('asc' oder 'desc'). 
        
    Returns:
        dict: Ein Dictionary mit den Buchungsdaten.
    """

    # 1. Paginierungsparameter berechnen
    pagenr = max(1, pagenr)
    limit = max(1, limit)
    offset = (pagenr - 1) * limit

    # 2. Filter und Sortierung aufbauen
    
    # Basispfad für Debitoren-Buchungen
    endpoint = 'DEB/Buchung'
    
    # Proffix-Filterlogik anwenden
    if not column or not search_input:
        filter_query = ""
    else:
        # ACHTUNG: Die Filter in Proffix sind sehr spezifisch. 
        # Nummern wie Belegnummern (BelegNr) werden direkt verwendet;
        # Strings wie Adressnamen müssen in Hochkommata eingeschlossen werden.
        if column in ["BelegNr", "AdressNr"]:
             filter_query = f"{column}=={search_input}"
        else:
             filter_query = f"{column}=='{search_input}'"
    
    # Parameter für den GET-Request
    params = {
        'offset': offset,
        'limit': limit,
    }
    
    if filter_query:
        params['filter'] = filter_query
        
    # Sortierung hinzufügen (Sortierung im Proffix-API ist oft komplexer, 
    # wir verwenden hier eine einfache Spalten- und Richtungs-Sortierung)
    params['sort'] = f"{column} {sorting}" if column else f"Belegdatum {sorting}"


    logging.info(f"Fetching bookings. Filter: {params.get('filter')}, Sort: {params.get('sort')}")

    # 3. Proffix API Call (GET)
    try:
        response = perform_proffix_request('GET', endpoint, params=params)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to fetch bookings from Proffix: {e}")

    # 4. Ergebnis prüfen
    if response.status_code != 200:
        logging.error(f'Proffix API call "{endpoint}" failed! Status: {response.status_code}, Response: {response.text}')
        raise RuntimeError(f"Proffix Error fetching bookings: {response.text}")

    bookings = response.json()
    
    logging.info(f"Successfully fetched {len(bookings)} bookings.")

    # 5. Rückgabe der strukturierten Daten
    return {
        "page_number": pagenr,
        "page_size": limit,
        "bookings": bookings,
        # Hinweis: Um die Gesamtanzahl (totalinvoices aus dem Originalcode) zu erhalten,
        # müsste ein separater Count-Request oder die Auswertung des Headers erfolgen.
    }


def search(column, search_input, pagenr, limit):
    """
    Alias für Abwärtskompatibilität (die ursprüngliche, einfache Suchfunktion)
    """
    return get_bookings(
        pagenr=pagenr, 
        limit=limit, 
        column=column, 
        search_input=search_input, 
        sorting='desc'
    )
    
# Die Funktion 'pagination' wurde entfernt.
