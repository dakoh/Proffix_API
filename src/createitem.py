'''
Calls item creation api if needed.
Uses centralized session management and sends Kafka events upon creation.
'''
import os
import logging
import json
import sys
import requests 

# Import der neuen, zentralen Module
from proffix_session import perform_proffix_request
from kafka_producer import send_event # Wir verwenden dies, um asynchron zu benachrichtigen

# --- Konfiguration & Logging (Unverändert) ---
LOGLEVEL = os.environ.get('LOG_LEVEL', logging.INFO)
logging.basicConfig(
    format='%(asctime)s %(levelname)-8s %(message)s',
    level=LOGLEVEL,
    datefmt='%d.%m.%Y %H:%M:%S')

# DATENBANK-VARIABLEN (DBNAME, USER, etc.) wurden entfernt!
# Die Proffix-API-Variablen werden direkt in proffix_session.py verwendet.

def createitem(message):
    """
    Sucht nach einem Artikel in Proffix und erstellt ihn, falls er fehlt.
    Löst ein Kafka-Event aus, wenn ein neuer Artikel erstellt wird.

    Args:
        message (dict|str): Enthält die Artikelinformationen in 'items'[0].

    Returns:
        str: Die Proffix ArtikelNr des gefundenen oder neu erstellten Artikels.
    """
    
    # 1. Message-Parsing
    if not isinstance(message, dict):
        try:
            message_json = json.loads(message)
        except json.JSONDecodeError as e:
            raise ValueError(f"Message is not valid JSON: {e}")
    else:
        message_json = message

    if 'items' not in message_json or not message_json['items']:
        raise ValueError("Message must contain 'items' array.")
        
    items = message_json['items'][0]
    
    # Annahme: 'taxcode' ist die Proffix Steuercodenummer (z.B. '401')
    tax_nr = items['taxcode'] 

    # --- 2. Duplikat-Check (Proffix API) ---
    
    # Filter-Definition: Suche nach gleicher Bezeichnung1, Steuercode und Verkaufspreis1
    # ACHTUNG: Der Filter muss URL-kodiert werden. requests.get mit 'params' übernimmt dies.
    filter_value = f"bezeichnung1=='{items['description']}',steuercode=='{tax_nr}',verkaufspreis1=='{items['sellprice']}'"
    
    check_params = {'filter': filter_value}
    
    logging.info("Checking for existing item in Proffix...")

    try:
        response = perform_proffix_request('GET', 'LAG/Artikel', params=check_params)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to check item existence in Proffix: {e}")

    if response.status_code != 200:
        raise RuntimeError(f"Proffix check item error: Status {response.status_code}, Text: {response.text}")
        
    existing_items = response.json()
        
    # Wenn Duplikat gefunden: ItemID zurückgeben
    if len(existing_items) >= 1:
        itemid = existing_items[0]['ArtikelNr']
        logging.info(f"Existing item found. Returning ArtikelNr: {itemid}")
        
        # Senden eines KAFKA-Events, dass das Item bereits existiert (optional)
        send_event('PROFFIX_ITEM_FOUND', {'ArtikelNr': itemid, 'status': 'existing'})
        
        return itemid

    # --- 3. Artikel erstellen ---
    logging.info(f"Item not found. Creating new item with ArtikelNr: {items['itemid']}")

    payload = {
        "ArtikelNr": items['itemid'],
        "Bezeichnung1": items['description'],
        "Verkaufspreis1": items['sellprice'],
        # Stammdaten-Codes werden direkt verwendet (DB-Lookup entfernt)
        "Steuercode": {"SteuercodeNr": tax_nr}, 
        # Feste Codes:
        "EinheitLager": {"EinheitNr": "1", "Bezeichnung": "Stück", "Abkuerzung": "Stk"},
        "EinheitRechnung": {"EinheitNr": "1", "Bezeichnung": "Stück", "Abkuerzung": "Stk"},
        "Ertragskonto": {"KontoNr": "6040"},
        "Artikelklasse": {"ArtikelklasseNr": "IOM"},
        "Artikelgruppe": {"ArtikelgruppeNr": "1000"},
        "Artikeluntergruppe": {"ArtikeluntergruppeNr": "5500"}
        # Weitere leere Felder aus dem Original wurden weggelassen, da sie optional sind
    }
    
    try:
        create_response = perform_proffix_request('POST', 'LAG/Artikel', json_data=payload)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to create item in Proffix: {e}")

    if create_response.status_code != 201:
        logging.error(f'Proffix API call to create item failed! Status: {create_response.status_code}, Response: {create_response.text}')
        raise ValueError(f"Proffix Error creating item: {create_response.text}")

    # 4. Abfragen der Artikelnummer nach Erstellung (zurückgegebene ID verifizieren)
    logging.info("Item created successfully. Retrieving final ArtikelNr...")
    
    try:
        get_response_final = perform_proffix_request('GET', 'LAG/Artikel', params=check_params)
    except RuntimeError as e:
        # Item ist erstellt, aber wir können die ID nicht abrufen.
        logging.error(f"Item created, but failed to retrieve final ArtikelNr due to connection error: {e}")
        return "Item created, but ID retrieval failed (Connection error)."
    
    if get_response_final.status_code == 200:
        item_json = get_response_final.json()
        if len(item_json) > 0:
            itemid = item_json[0]['ArtikelNr']
            logging.info(f"Successfully retrieved new ArtikelNr: {itemid}")
            
            # --- KAFKA INTEGRATION ---
            # Senden eines asynchronen Events über den Kafka Producer
            send_event('PROFFIX_ITEM_CREATED', {'ArtikelNr': itemid, 'description': items['description']})
            
            return itemid
            
    # Fallback
    logging.error("Item created, but could not be verified via filter.")
    return "Item created, but verification failed."