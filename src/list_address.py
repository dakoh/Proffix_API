
# src/list_address.py
# Modul zur Abfrage und Filterung von Adressen über die zentrale proffix_session.

import logging
from .proffix_session import perform_proffix_request
from requests.exceptions import HTTPError, RequestException

logger = logging.getLogger(__name__)

def get_address_page(page_nr: int, sorting: str, limit: int):
    """
    Ruft eine Seite von Adressen ab, sortiert und limitiert die Ergebnisse.
    
    Args:
        page_nr: Die gewünschte Seitennummer (beginnend bei 1).
        sorting: Das Feld, nach dem sortiert werden soll (z.B. 'AdressNr').
        limit: Die maximale Anzahl der Einträge pro Seite.

    Returns:
        Das JSON-Daten-Dictionary der Proffix-Antwort.
    """
    
    # Der Offset wird vom Backend berechnet, daher senden wir nur die Parameter.
    offset = (page_nr - 1) * limit
    
    # Das Abmelden/Login wird von perform_proffix_request verwaltet.
    # Die Sortier-, Offset- und Limit-Parameter werden als 'params' gesendet.
    params = {
        "sort": sorting,
        "offset": offset,
        "limit": limit
    }
    
    try:
        logger.info(f"Sende Anfrage für ADR/Adresse: Seite {page_nr}, Limit {limit}, Sortierung {sorting}")
        
        response = perform_proffix_request(
            method="GET",
            endpoint="ADR/Adresse",
            params=params
        )
        
        # raise_for_status() wurde bereits in perform_proffix_request aufgerufen, 
        # aber wir parsen hier die Antwort.
        data = response.json()
        
        logger.info(f"Adresse Abfrage erfolgreich. {len(data)} Einträge erhalten.")
        return data
        
    except HTTPError as e:
        logger.error(f"HTTP Fehler beim Abruf der Adressen: {e.response.status_code}. Details: {e.response.text}")
        raise RuntimeError(f"API-Abfrage fehlgeschlagen: HTTP {e.response.status_code}") from e
    except RequestException as e:
        logger.error(f"Verbindungsfehler beim Abruf der Adressen: {str(e)}")
        raise RuntimeError(f"Verbindungsfehler zur Proffix API: {str(e)}") from e
    except Exception as e:
        logger.error(f"Unerwarteter Fehler beim Abruf der Adressen: {type(e).__name__}: {str(e)}")
        raise RuntimeError(f"Unerwarteter Fehler im Adressmodul: {str(e)}") from e


def search_address(column: str, search_input: str, page_nr: int, limit: int):
    """
    Sucht Adressen basierend auf einem Filterausdruck.

    Args:
        column: Die Spalte, in der gesucht werden soll (z.B. 'Name', 'AdressNr').
        search_input: Der Suchwert.
        page_nr: Die gewünschte Seitennummer.
        limit: Die maximale Anzahl der Einträge pro Seite.

    Returns:
        Das JSON-Daten-Dictionary der Proffix-Antwort.
    """
    
    offset = (page_nr - 1) * limit


def get_address_by_id(address_id: str):
    """
    Ruft eine spezifische Adresse anhand ihrer ID ab.
    
    Args:
        address_id: Die ID der abzurufenden Adresse (z.B. '1').

    Returns:
        Das JSON-Daten-Dictionary der Proffix-Antwort (ein einzelnes Objekt).
    """
    
    endpoint = f"ADR/Adresse/{address_id}"
    
    try:
        logger.info(f"Sende Anfrage für {endpoint}")
        
        response = perform_proffix_request(
            method="GET",
            endpoint=endpoint
        )
        
        data = response.json()
        
        logger.info(f"Adresse {address_id} erfolgreich abgerufen.")
        return data
        
    except HTTPError as e:
        logger.error(f"HTTP Fehler beim Abruf von Adresse {address_id}: {e.response.status_code}. Details: {e.response.text}")
        raise RuntimeError(f"API-Abfrage fehlgeschlagen: HTTP {e.response.status_code}") from e
    except RequestException as e:
        logger.error(f"Verbindungsfehler beim Abruf von Adresse {address_id}: {str(e)}")
        raise RuntimeError(f"Verbindungsfehler zur Proffix API: {str(e)}") from e
    except Exception as e:
        logger.error(f"Unerwarteter Fehler beim Abruf von Adresse {address_id}: {type(e).__name__}: {str(e)}")
        raise RuntimeError(f"Unerwarteter Fehler im Adressmodul: {str(e)}") from e



    # Generieren des Filters nach Proffix-Spezifikation (Strings benötigen Anführungszeichen, Zahlen nicht)
    if column in ["AdressNr", "KreditorNr", "DebitorNr"]:
        filter_expression = f"{column}=={search_input}"
    else:
        # Für alle anderen Felder (Name, Ort, etc.)
        filter_expression = f"{column}=='{search_input}'"

    params = {
        "filter": filter_expression,
        "offset": offset,
        "limit": limit
    }
    
    try:
        logger.info(f"Sende Filter-Anfrage für ADR/Adresse: Filter '{filter_expression}', Seite {page_nr}")
        
        response = perform_proffix_request(
            method="GET",
            endpoint="ADR/Adresse",
            params=params
        )
        
        data = response.json()
        
        logger.info(f"Adresse Filter-Abfrage erfolgreich. {len(data)} Einträge gefunden.")
        return data
        
    except HTTPError as e:
        logger.error(f"HTTP Fehler beim Abruf der Adressen (Filter): {e.response.status_code}. Details: {e.response.text}")
        raise RuntimeError(f"API-Abfrage fehlgeschlagen: HTTP {e.response.status_code}") from e
    except RequestException as e:
        logger.error(f"Verbindungsfehler beim Abruf der Adressen (Filter): {str(e)}")
        raise RuntimeError(f"Verbindungsfehler zur Proffix API: {str(e)}") from e
    except Exception as e:
        logger.error(f"Unerwarteter Fehler beim Abruf der Adressen (Filter): {type(e).__name__}: {str(e)}")
        raise RuntimeError(f"Unerwarteter Fehler im Adressmodul: {str(e)}") from e