'''
Central module for Payroll (LOH) queries in Proffix.
Provides limited access to employee data and payroll types.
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


def get_employee_data(pagenr: int, limit: int, filter_query: str = None):
    """
    Ruft Personalstammdaten aus Proffix ab.
    
    Args:
        pagenr (int): Die gewünschte Seitennummer (beginnt bei 1).
        limit (int): Die maximale Anzahl von Einträgen pro Seite.
        filter_query (str, optional): Ein Proffix-Filter-String (z.B. "Name=='Muster'").

    Returns:
        dict: Ein Dictionary mit den Mitarbeiter-Daten.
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
        
    endpoint = 'LOH/Mitarbeiter'
    logging.info(f"Fetching LOH employee data. Filter: {params.get('filter')}")

    try:
        response = perform_proffix_request('GET', endpoint, params=params)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to fetch employee data from Proffix: {e}")

    if response.status_code != 200:
        logging.error(f'Proffix API call "{endpoint}" failed! Status: {response.status_code}, Response: {response.text}')
        raise RuntimeError(f"Proffix Error fetching employee data: {response.text}")

    employees = response.json()
    
    return {
        "page_number": pagenr,
        "page_size": limit,
        "employees": employees,
    }
