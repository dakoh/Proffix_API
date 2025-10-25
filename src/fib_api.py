'''
Central module for Financial Accounting (FIB) queries in Proffix.
Provides access to accounts (Konten) and general ledger bookings (Buchungen).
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


def get_accounts(pagenr: int, limit: int, filter_query: str = None):
    """
    Ruft Konten (Kontenplan) aus Proffix ab.
    
    Args:
        pagenr (int): Die gewünschte Seitennummer (beginnt bei 1).
        limit (int): Die maximale Anzahl von Konten pro Seite.
        filter_query (str, optional): Ein Proffix-Filter-String (z.B. "KontoNr==1000").

    Returns:
        dict: Ein Dictionary mit den Konten-Daten.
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
    
    endpoint = 'FIB/Konto'
    logging.info(f"Fetching accounts. Filter: {params.get('filter')}")

    try:
        response = perform_proffix_request('GET', endpoint, params=params)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to fetch accounts from Proffix: {e}")

    if response.status_code != 200:
        logging.error(f'Proffix API call "{endpoint}" failed! Status: {response.status_code}, Response: {response.text}')
        raise RuntimeError(f"Proffix Error fetching accounts: {response.text}")

    accounts = response.json()
    
    return {
        "page_number": pagenr,
        "page_size": limit,
        "accounts": accounts,
    }


def get_fib_bookings(pagenr: int, limit: int, posting_year: int = None, filter_query: str = None):
    """
    Ruft FIB-Buchungen (Allgemeines Journal) ab.
    
    Args:
        pagenr (int): Die gewünschte Seitennummer (beginnt bei 1).
        limit (int): Die maximale Anzahl von Buchungen pro Seite.
        posting_year (int, optional): Filtert nach dem Buchungsjahr (relevant für FIB).
        filter_query (str, optional): Ein Proffix-Filter-String.

    Returns:
        dict: Ein Dictionary mit den Buchungs-Daten.
    """

    pagenr = max(1, pagenr)
    limit = max(1, limit)
    offset = (pagenr - 1) * limit
    
    filter_list = []
    if posting_year:
        filter_list.append(f"Buchungsjahr=={posting_year}")
    if filter_query:
        filter_list.append(filter_query)
        
    params = {
        'offset': offset,
        'limit': limit,
    }
    
    if filter_list:
        params['filter'] = ','.join(filter_list)
        
    endpoint = 'FIB/Buchung'
    logging.info(f"Fetching FIB bookings. Filter: {params.get('filter')}")

    try:
        response = perform_proffix_request('GET', endpoint, params=params)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to fetch FIB bookings from Proffix: {e}")

    if response.status_code != 200:
        logging.error(f'Proffix API call "{endpoint}" failed! Status: {response.status_code}, Response: {response.text}')
        raise RuntimeError(f"Proffix Error fetching FIB bookings: {response.text}")

    bookings = response.json()
    
    return {
        "page_number": pagenr,
        "page_size": limit,
        "fib_bookings": bookings,
    }
