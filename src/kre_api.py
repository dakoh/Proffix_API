'''
Central module for Creditor (KRE) queries in Proffix.
Provides access to supplier invoices and open items (liabilities).
'''
import os
import logging
import json
import requests

# Import des zentralen Session Managers
from proffix_session import perform_proffix_request

LOGLEVEL = os.environ.get('LOG_LEVEL', logging.INFO)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s %(message)s',
    level=LOGLEVEL,
    datefmt='%d.%m.%Y %H:%M:%S')


def get_supplier_bookings(pagenr: int, limit: int, filter_query: str = None):
    """
    Ruft Kreditoren-Buchungen (Lieferantenrechnungen) aus Proffix ab.
    
    Args:
        pagenr (int): Die gewünschte Seitennummer (beginnt bei 1).
        limit (int): Die maximale Anzahl von Buchungen pro Seite.
        filter_query (str, optional): Ein Proffix-Filter-String (z.B. "AdressNr==100").

    Returns:
        dict: Ein Dictionary mit den Buchungs-Daten.
    """

    pagenr = max(1, pagenr)
    limit = max(1, limit)
    offset = (pagenr - 1) * limit
    
    params = {
        'offset': offset,
        'limit': limit,
    }
    
    if filter_query:
        params['filter'] = filter_query
        
    endpoint = 'KRE/Buchung'
    logging.info(f"Fetching KRE bookings. Filter: {params.get('filter')}")

    try:
        response = perform_proffix_request('GET', endpoint, params=params)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to fetch KRE bookings from Proffix: {e}")

    if response.status_code != 200:
        logging.error(f'Proffix API call "{endpoint}" failed! Status: {response.status_code}, Response: {response.text}')
        raise RuntimeError(f"Proffix Error fetching KRE bookings: {response.text}")

    bookings = response.json()
    
    return {
        "page_number": pagenr,
        "page_size": limit,
        "kre_bookings": bookings,
    }


def get_supplier_open_items(pagenr: int, limit: int, filter_query: str = None):
    """
    Ruft Offene Posten der Kreditoren (noch nicht bezahlte Lieferantenrechnungen) ab.
    """

    pagenr = max(1, pagenr)
    limit = max(1, limit)
    offset = (pagenr - 1) * limit
    
    params = {
        'offset': offset,
        'limit': limit,
    }
    
    if filter_query:
        params['filter'] = filter_query
        
    endpoint = 'KRE/OffenePosten'
    logging.info(f"Fetching KRE open items. Filter: {params.get('filter')}")

    try:
        response = perform_proffix_request('GET', endpoint, params=params)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to fetch KRE open items from Proffix: {e}")

    if response.status_code != 200:
        logging.error(f'Proffix API call "{endpoint}" failed! Status: {response.status_code}, Response: {response.text}')
        raise RuntimeError(f"Proffix Error fetching KRE open items: {response.text}")

    items = response.json()
    
    return {
        "page_number": pagenr,
        "page_size": limit,
        "kre_open_items": items,
    }