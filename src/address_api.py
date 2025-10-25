# src/address_api.py

'''
Central module for address queries in Proffix, combining pagination and search logic.
Uses the centralized session manager (proffix_session.py).
'''
import os
import logging
import json
import requests

# Import der zentralen Module
from proffix_session import perform_proffix_request, PROFFIX_TEST_MODE 

LOGLEVEL = os.environ.get('LOG_LEVEL', logging.INFO)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s %(message)s',
    level=LOGLEVEL,
    datefmt='%d.%m.%Y %H:%M:%S')


def get_addresses(pagenr: int, limit: int, sorting: str = None, column: str = None, search_input: str = None):
    """
    Ruft Adressen aus Proffix ab. Unterstützt Paginierung, Sortierung und Filterung (Suche).
    """

    # 1. Paginierungsparameter berechnen
    pagenr = max(1, pagenr)
    limit = max(1, limit)
    offset = (pagenr - 1) * limit
    
    params = {
        'offset': offset,
        'limit': limit,
    }

    # 2. Filter und Sortierung aufbauen
    filter_list = ["Adressgruppen@='KUND'"]
    
    if search_input and column:
        search_input = search_input.strip()
        
        if column == "AdressNr":
            filter_list.append(f"{column}=={search_input}")
        else:
            filter_list.append(f"{column}=='{search_input}'")

    if sorting and column:
        params['sort'] = f"{column} {sorting}"
    
    params['filter'] = ','.join(filter_list)
    
    logging.info(f"Fetching addresses. Filter: {params.get('filter')}, Sort: {params.get('sort')}")

    # 3. Proffix API Call (GET)
    try:
        raw_response = perform_proffix_request('GET', 'ADR/Adresse', params=params)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to fetch addresses from Proffix: {e}")

    # 4. Ergebnis prüfen und Daten extrahieren
    if PROFFIX_TEST_MODE:
        # TEST-MODUS gibt ein Tupel (Daten, Status-Code) zurück
        addresses = raw_response[0]
        status_code = raw_response[1]
        
        if status_code != 200:
            logging.error(f'Test-Modus Fehler: Status {status_code}')
            raise RuntimeError(f"Test-Modus Fehler beim Abrufen der Adressen: {addresses}")

    else:
        # LIVE-MODUS gibt das requests.Response-Objekt zurück
        response = raw_response
        
        if response.status_code != 200: 
            logging.error(f'Proffix API call "GET addresses" failed! Status: {response.status_code}, Response: {response.text}')
            raise RuntimeError(f"Proffix Error fetching addresses: {response.text}")
        
        addresses = response.json()


    # 5. Rückgabe der strukturierten Daten
    return {
        "page_number": pagenr,
        "page_size": limit,
        "addresses": addresses,
    }


def addresspage(pagenr, sorting, limit):
    """ Alias für Abwärtskompatibilität (Paginierung) """
    sort_column = "Name" 
    sort_order = sorting.lower() if sorting else "asc"
    
    return get_addresses(pagenr=pagenr, limit=limit, sorting=sort_order, column=sort_column)


def addresssearch(column, search_input, pagenr, limit):
    """ Alias für Abwärtskompatibilität (Suche) """
    return get_addresses(pagenr=pagenr, limit=limit, column=column, search_input=search_input)