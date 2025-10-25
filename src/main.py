# src/main.py

'''
Central API Gateway for the Proffix_API middleware.
Exposes only the five requested modules (ADR, DEB, KRE, FIB, LOH).
'''
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict, Any

# Import der lokalen Test- und Session-Logik (Relativ-Imports)
from .proffix_session import PROFFIX_TEST_MODE
from .proffix_test_runner import run_proffix_tests

# Import aller zentralen API-Module
# ADR
# KORREKTUR: Importiere die neuen Funktionen, inkl. get_address_by_id
from .list_address import get_address_page, search_address, get_address_by_id 
from .editaddress import editaddress 
# DEB
from .invoice_api import get_bookings as get_deb_bookings 
# FIB
from .fib_api import get_accounts, get_fib_bookings
# KRE
from .kre_api import get_supplier_bookings, get_supplier_open_items
# LOH
from .loh_api import get_employee_data


# --- APP INITIALISIERUNG ---
app = FastAPI(
    title="Proffix API Gateway (Core Modules)",
    version="1.0.0",
    description="Middleware for ADR, DEB,FIB access."
)

# Hilfsfunktion, um Proffix-Fehler abzufangen
def handle_proffix_error(e: RuntimeError):
    """Konvertiert eine RuntimeError (mit Proffix-Fehlerdetails) in einen HTTP 500 Fehler."""
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Proffix Error: {e}")

# ====================================================================
# 0. TEST-ENDPUNKT (Wird nur bei PROFFIX_TEST_MODE=true genutzt)
# ====================================================================

@app.get("/api/v1/proffix/run_tests", summary="Führt die Test-Suite aus (nur im Testmodus)")
async def run_proffix_tests_endpoint():
    """
    Dieser Endpunkt führt die gesamte Test-Suite aus, wenn der Testmodus aktiv ist.
    """
    if not PROFFIX_TEST_MODE:
        # Rückgabe im Live-Modus
        return JSONResponse(
            status_code=403,
            content={
                "status": "SKIPPED",
                "message": "Testmodus ist DEAKTIVIERT. Um Tests auszuführen, setzen Sie 'PROFFIX_TEST_MODE=true' in Ihrer .env-Datei. Dies erzwingt die DB TESTAG.",
                "mode": "Live"
            }
        )

    # Ruft die ausgelagerte Test-Logik auf
    try:
        test_results = run_proffix_tests()
        
        return JSONResponse(
            status_code=200, 
            content={
                "status": "SUCCESS",
                "mode": "TESTAG-Live-Check",
                "message": "Proffix Testprogramm erfolgreich ausgeführt. Überprüfen Sie die einzelnen Schritte.",
                "test_results": test_results # Die vollständige Rückgabe
            }
        )
    except Exception as e:
        # Fängt Fehler ab, die außerhalb von run_proffix_tests() auftreten
        return JSONResponse(
            status_code=500, 
            content={"status": "CRITICAL_ERROR", "detail": f"Unerwarteter Fehler im Test-Runner: {str(e)}"}
        )


# ====================================================================
# 1. ADR: ADRESSEN (Lesen/Schreiben)
# ====================================================================

@app.get("/addresses", summary="Sucht und paginiert Adressen (ADR)")
def list_addresses_endpoint(
    page: int = 1, 
    limit: int = 50, 
    search_input: Optional[str] = None, 
    column: Optional[str] = None, 
    sorting: str = "AdressNr" 
):
    try:
        if search_input and column:
            # Wenn Suchparameter vorhanden sind, nutze die Suchfunktion
            return search_address(column=column, search_input=search_input, page_nr=page, limit=limit)
        else:
            # Ansonsten nutze die Paginierungsfunktion
            return get_address_page(page_nr=page, sorting=sorting, limit=limit)
            
    except RuntimeError as e:
        raise handle_proffix_error(e)


@app.get("/addresses/{address_id}", summary="Ruft eine einzelne Adresse anhand der ID ab (ADR)")
def get_single_address_endpoint(address_id: str):
    """
    Ruft eine spezifische Adresse anhand ihrer Adressnummer (ID) ab.
    """
    try:
        address_data = get_address_by_id(address_id)
        return address_data
    except RuntimeError as e:
        raise handle_proffix_error(e)


@app.patch("/addresses/{address_id}", summary="Aktualisiert eine bestehende Adresse (ADR)")
def update_address_endpoint(address_id: str, data: Dict[str, Any]):
    """Erfordert 'custaddress' Daten im Body."""
    message = {"addressid": address_id, "custaddress": data}
    try:
        editaddress(message)
        return {"status": "success", "message": f"Address {address_id} updated and event sent."}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Validation Error: {e}")
    except RuntimeError as e:
        raise handle_proffix_error(e)

# ====================================================================
# 2. DEB: DEBITOREN (Lesen)
# ====================================================================

@app.get("/bookings/debitor", summary="Sucht und paginiert Debitoren-Buchungen (DEB)")
def list_deb_bookings_endpoint(
    page: int = 1, limit: int = 50, column: str = "Belegdatum", search_input: Optional[str] = None
):
    try:
        return get_deb_bookings(page, limit, column, search_input)
    except RuntimeError as e:
        raise handle_proffix_error(e)

# ====================================================================
# 3. KRE: KREDITOREN (Lesen)
# ====================================================================

@app.get("/bookings/creditor", summary="Sucht und paginiert Kreditoren-Buchungen (KRE)")
def list_kre_bookings_endpoint(
    page: int = 1, limit: int = 50, filter_query: Optional[str] = None
):
    try:
        return get_supplier_bookings(page, limit, filter_query)
    except RuntimeError as e:
        raise handle_proffix_error(e)

@app.get("/open-items/creditor", summary="Ruft offene Posten der Kreditoren ab (KRE)")
def list_kre_open_items_endpoint(
    page: int = 1, limit: int = 50, filter_query: Optional[str] = None
):
    try:
        return get_supplier_open_items(page, limit, filter_query)
    except RuntimeError as e:
        raise handle_proffix_error(e)


# ====================================================================
# 4. FIB: FINANZBUCHHALTUNG (Lesen)
# ====================================================================

@app.get("/accounts", summary="Ruft den Kontenplan ab (FIB)")
def list_accounts_endpoint(page: int = 1, limit: int = 50, filter_query: Optional[str] = None):
    try:
        return get_accounts(page, limit, filter_query)
    except RuntimeError as e:
        raise handle_proffix_error(e)

@app.get("/bookings/fib", summary="Sucht und paginiert FIB-Buchungen (FIB)")
def list_fib_bookings_endpoint(
    page: int = 1, limit: int = 50, posting_year: Optional[int] = None, filter_query: Optional[str] = None
):
    try:
        return get_fib_bookings(page, limit, posting_year, filter_query)
    except RuntimeError as e:
        raise handle_proffix_error(e)

# ====================================================================
# 5. LOH: LOHNBUCHHALTUNG (Lesen)
# ====================================================================

@app.get("/employees", summary="Sucht und paginiert Mitarbeiterdaten (LOH)")
def list_employee_data_endpoint(
    page: int = 1, limit: int = 50, filter_query: Optional[str] = None
):
    try:
        return get_employee_data(page, limit, filter_query)
    except RuntimeError as e:
        raise handle_proffix_error(e)