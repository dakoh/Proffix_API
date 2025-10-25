# src/proffix_test_runner.py

import logging
from .proffix_session import perform_proffix_request, API_DB
from requests.exceptions import HTTPError

# Logging-Konfiguration
logger = logging.getLogger(__name__)

def run_proffix_tests():
    """
    Führt einen Live-Test gegen die konfigurierte Proffix-Datenbank aus (TESTAG oder PXIOMARKET).
    """
    results = {}
    
    # --- 1. Test: Login und Filter-Abfrage (ADR/Adresse/Filter) ---
    login_step_name = f"Step 1: Login & Filter ({API_DB})"
    
    try:
        response = perform_proffix_request(
            method="GET", 
            endpoint="ADR/Adresse/Filter", 
            params={"EintraegeProSeite": 2}
        )
        
        # response ist IMMER ein requests.Response Objekt
        response.raise_for_status() 
        data = response.json()
            
        # Speichern der ersten 2 gefundenen Einträge im Detail
        output_data = data[:2] if isinstance(data, list) else data
        
        results[login_step_name] = {
            "status": "SUCCESS",
            "details": f"Login (und Token-Abruf) erfolgreich. {len(data)} Einträge gefunden.",
            "result_data": output_data # Speichert die gefundenen Einträge
        }
        
    except HTTPError as e:
        results[login_step_name] = {
            "status": "FAILED",
            "details": f"CRITICAL - Login fehlgeschlagen: HTTP Error {e.response.status_code}. Response: {e.response.text}",
            "result_data": None
        }
        return results 
    except RuntimeError as e:
        results[login_step_name] = {
            "status": "FAILED",
            "details": f"CRITICAL - Login fehlgeschlagen: Unerwarteter Fehler beim Login-Prozess: {str(e)}",
            "result_data": None
        }
        return results
    except Exception as e:
        results[login_step_name] = {
            "status": "FAILED",
            "details": f"CRITICAL - Unerwarteter Fehler im Login-Testschritt: {type(e).__name__}: {str(e)}",
            "result_data": None
        }
        return results

    # --- 2. Test: Abruf einer spezifischen Adresse (GET ADR/Adresse/1) ---
    address_step_name = "Step 2: GET ADR/Adresse/1"
    
    try:
        response = perform_proffix_request(
            method="GET", 
            endpoint="ADR/Adresse/1"
        )
        
        # response ist IMMER ein requests.Response Objekt
        response.raise_for_status()
        address_data = response.json()
        
        # Prüfen auf ein einzelnes Dictionary-Objekt (wie erwartet bei ID-Abfrage)
        if isinstance(address_data, dict) and 'id' in address_data:
            results[address_step_name] = {
                "status": "SUCCESS",
                "details": f"Adresse 1 erfolgreich abgerufen. Name: {address_data.get('Name', 'N/A')}",
                "result_data": address_data # Speichert die Adresse
            }
        else:
             results[address_step_name] = {
                "status": "FAILED",
                "details": f"Abfrage erfolgreich, aber unerwartete Antwortstruktur. Erwartet: Dictionary mit 'id'.",
                "result_data": address_data 
            }
            
    except RuntimeError as e:
        results[address_step_name] = {
            "status": "FAILED",
            "details": f"Fehler beim Abruf von ADR/Adresse/1: {str(e)}",
            "result_data": None
        }
    except HTTPError as e:
        results[address_step_name] = {
            "status": "FAILED",
            "details": f"HTTP Error beim Abruf von ADR/Adresse/1: {e.response.status_code}. Details: {e.response.text}",
            "result_data": None
        }
    except Exception as e:
        results[address_step_name] = {
            "status": "FAILED",
            "details": f"Unerwarteter Fehler beim Abruf von ADR/Adresse/1: {type(e).__name__}: {str(e)}",
            "result_data": None
        }

    return results