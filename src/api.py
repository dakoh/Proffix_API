"""
All single apis that can be called independently
"""

import os
import json
import logging
import sys
# WICHTIG: Stellen Sie sicher, dass ALLE Import-Funktionen (z.B. createAddress)
# in den jeweiligen .py Dateien KEINE DB-Logik (psycopg2) mehr enthalten!
from createAddress import createaddress
from createItem import createitem
from pushToQueue import pushtoqueue
from createInvoice import createinvoice, createinvoicemenu
from editAddress import editaddress
from updateInvoices import updateinvoices
from readQueueAndCreateInvoice import readqueueandcreateinvoice
from importAddresses import import_address
from listInvoices import pagination, search
from listAddresses import addresspage, addresssearch
from listItems import itempage, itemsearch
from listQueue import queuepage, queuesearch
from createInvoiceNumber import generate_invoice_number
from dashboard import (
    get_dash_cards,
    post_open_invoices,
    get_revenue_per_month,
    get_top_invoices,
)
from flask import Flask, request, jsonify
from io_notify import io_notify
import traceback

# --- 1. Logging und Konfiguration ---

# Set logging level to value passed as environment
LOGLEVEL = os.environ.get("LOG_LEVEL", logging.INFO)
logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    level=LOGLEVEL,
    datefmt="%d.%m.%Y %H:%M:%S",
)

# DATENBANK-VARIABLEN ENTFERNT!
# DBNAME = os.environ.get("DBNAME")
# USER = os.environ.get("USER")
# PASSWORD = os.environ.get("PASSWORD")
# HOST = os.environ.get("HOST")
# PORT = os.environ.get("PORT")

# Create Flask
flask = Flask(__name__)


@flask.route("/", methods=["POST", "GET"])
def test1_api():
    """Health check endpoint"""
    return "proffix api call working successfully (Service is UP)", 200


@flask.route("/createaddress", methods=["POST"])
def create_address():
    if request.form.get("message"):
        message = request.form.get("message")
    else:
        return (
            jsonify({"internal_code": 500, "message": "message is a required field."}),
            400,
        )

    response = createaddress(message)

    if isinstance(response, int):
        return (
            jsonify(
                {"message": "address_created", "addressid": response, "status": True}
            ),
            200,
        )
    else:
        return (
            jsonify(
                {
                    "error": response,
                    "message": "address_creation_failed",
                    "status": False,
                }
            ),
            400,
        )


@flask.route("/createitem", methods=["POST"])
def create_item():
    if request.form.get("message"):
        logging.info("message")
        message = request.form.get("message")
    else:
        return (
            jsonify({"internal_code": 500, "message": "message is a required field."}),
            400,
        )
    createitem(message)
    return (
        jsonify(
            {
                "internal_code": 200,
                "message": "Data validated successfully",
                "input": message,
            }
        ),
        200,
    )


@flask.route("/pushtoqueue", methods=["POST"])
def push_to_queue():
    print("entered push_to_queue")
    if request.form.get("message"):
        logging.info("message")
        message = request.form.get("message")
    else:
        return (
            jsonify({"internal_code": 500, "message": "message is a required field."}),
            400,
        )

    if request.form.get("invoicedata"):
        logging.info("invoicedata")
        invoicedata = request.form.get("invoicedata")
    else:
        return (
            jsonify(
                {"internal_code": 500, "message": "invoicedata is a required field."}
            ),
            400,
        )

    # Logik muss in 'pushtoqueue' verlagert werden
    pushtoqueue(invoicedata, message)

    return (
        jsonify(
            {
                "internal_code": 200,
                "message": "Data validated successfully",
            }
        ),
        200,
    )


@flask.route("/readqueueandcreateinvoice", methods=["POST"])
def readqueue_and_createinvoice():
    try:
        if request.form.get("message"):
            message = json.loads(request.form.get("message"))
        else:
            return (
                jsonify(
                    {"internal_code": 500, "message": "message is a required field."}
                ),
                400,
            )

        # KOMPLETTE DB-LOGIK ENTFERNT (psycopg2, connect, curs.execute, commit)!
        
        response = []
        notpushed = []
        deleted_inv = []
        
        # Vereinfachte Annahme: Wir rufen die Hauptlogik auf
        for id in message:
            result = readqueueandcreateinvoice(id)
            if isinstance(result, str) and "error" in result.lower():
                 notpushed.append(id)
            else:
                 response.append(result)

        return (
            jsonify(
                {
                    "invoice_data": response,
                    "message": "invoice_pushed",
                    "not_pushed_invoices": notpushed,
                    "deleted_invoices": deleted_inv,
                    "status": True,
                }
            ),
            200,
        )
    except ValueError as error:
        exc_type, exc_obj, exc_tb = sys.exc_info()
        response = {
            "error_line": exc_tb.tb_lineno,
            "traceback": traceback.format_exc(chain=True),
            "message": error.args[0],
            "status": 400,
        }
        io_notify(str(response))
        return jsonify(response), 400
    except Exception as error:
        exc_type, exc_obj, exc_tb = sys.exc_info()
        response = {
            "internal_code": 500,
            "error_line": exc_tb.tb_lineno,
            "traceback": traceback.format_exc(chain=True),
            "message": str(error),
        }
        io_notify(str(response))
        return jsonify(response), 400


@flask.route("/createinvoice", methods=["POST"])
def create_invoice():
    if request.form.get("cid"):
        cid = request.form.get("cid")
    else:
        return (
            jsonify(
                {"internal_code": 500, "message": "cid is a required field."}
            ),
            400,
        )

    # KOMPLETTE DB-LOGIK ENTFERNT!
    try:
        # Die Logik muss die Datenquelle selbst verwalten
        createinvoicemenu(cid)
    except Exception as err:
        return (
            jsonify(
                {"error": str(err), "message": "invoice_creation_failed", "status": False}
            ),
            500,
        )

    return jsonify({"message": "invoice_created", "status": True}), 200


@flask.route("/listinvoicespage", methods=["POST", "GET"]) # HINZUGEFÜGT: GET
def listinvoicespage():
    # Standardwerte für GET
    invoice_date_input = ""
    invoice_number_input = ""
    due_date_input = ""
    address_input = ""
    page_nr = 1
    column = "InvoiceNumber"
    sorting = "ASC"
    limit = 10
    
    # Payload für POST
    if request.method == "POST":
        if request.form.get("message"):
            message = json.loads(request.form.get("message"))
            print(message)
            
            if message.get("invoice_date"): invoice_date_input = message["invoice_date"]
            if message.get("due_date"): due_date_input = message["due_date"]
            if message.get("invoice_number"): invoice_number_input = message["invoice_number"]
            if message.get("companyname"): address_input = message["companyname"]
            if message.get("page"): page_nr = message["page"]
            if message.get("column"): column = message["column"]
            if message.get("sorting"): sorting = message["sorting"]
            if message.get("limit"): limit = message["limit"]

        else:
            return (
                jsonify({"internal_code": 500, "message": "message is a required field for POST."}),
                400,
            )

    try:
        # Diese Funktion muss jetzt die Proffix API nutzen
        page = pagination(
            invoice_date_input,
            invoice_number_input,
            due_date_input,
            address_input,
            page_nr,
            column,
            sorting,
            limit,
        )
        responsejson = {
            # Wir nehmen an, dass die pagination-Funktion nun ein Tuple [JSON-String, Total] zurückgibt,
            # oder muss angepasst werden, da die DB-Logik entfernt wurde.
            "data": json.loads(page[0]) if isinstance(page, tuple) else json.loads(page),
            "total": page[1] if isinstance(page, tuple) else "N/A (DB removed)",
            "message": "invoices_listed",
            "status": True,
        }

        return responsejson, 200
    except Exception as err:
        logging.error(f"Error listing invoices: {err}")
        responsejson = {"message": "listing_invoices_failed", "status": False, "error": str(err)}
        return responsejson, 500


@flask.route("/listinvoicessearch", methods=["POST"])
def listinvoicessearch():
    if request.form.get("message"):
        message = request.form.get("message")
        message = json.loads(message)
    else:
        return (
            jsonify({"internal_code": 500, "message": "message is a required field."}),
            400,
        )

    # Suchfunktion muss die Proffix API nutzen
    filter_response = search(
        message["column"], message["search_input"], message["pagenr"], message["limit"]
    )

    return json.loads(filter_response), 200


@flask.route("/listaddressespage", methods=["POST", "GET"]) # HINZUGEFÜGT: GET
def listaddressespage():
    # Standardwerte für GET
    pagenr = 1
    sorting = "AdressNr"
    limit = 10

    # Payload für POST
    if request.method == "POST":
        if request.form.get("message"):
            message = json.loads(request.form.get("message"))
        else:
            return (
                jsonify({"internal_code": 500, "message": "message is a required field for POST."}),
                400,
            )
        
        # Werte aus dem Payload
        if message.get("pagenr"): pagenr = message["pagenr"]
        if message.get("sorting"): sorting = message["sorting"]
        if message.get("limit"): limit = message["limit"]

    try:
        # Diese Funktion muss jetzt die Proffix API nutzen und den JSON-String zurückgeben
        page = addresspage(pagenr, sorting, limit)
        
        responsejson = {
            "data": json.loads(page),
            "total": "N/A (DB removed)",
            "message": "addresses_listed",
            "status": True,
        }
        return jsonify(responsejson), 200
    except Exception as err:
        logging.error(f"Error listing addresses (Proffix connection test): {err}")
        responsejson = {"message": "listing_addresses_failed", "status": False, "error": str(err)}
        return jsonify(responsejson), 500


@flask.route("/listaddressessearch", methods=["POST"])
def listaddressessearch():
    if request.form.get("message"):
        message = request.form.get("message")
        message = json.loads(message)
    else:
        return (
            jsonify({"internal_code": 500, "message": "message is a required field."}),
            400,
        )

    # Suchfunktion muss die Proffix API nutzen
    filter_response = addresssearch(
        message["column"], message["search_input"], message["pagenr"], message["limit"]
    )

    return json.loads(filter_response), 200


@flask.route("/listitemspage", methods=["POST"])
def listitemspage():
    if request.form.get("message"):
        message = request.form.get("message")
        message = json.loads(message)
    else:
        return (
            jsonify({"internal_code": 500, "message": "message is a required field."}),
            400,
        )

    page = itempage(message["pagenr"], message["sorting"], message["limit"])

    return json.loads(page), 200


@flask.route("/listitemssearch", methods=["POST"])
def listitemssearch():
    if request.form.get("message"):
        message = request.form.get("message")
        message = json.loads(message)
    else:
        return (
            jsonify({"internal_code": 500, "message": "message is a required field."}),
            400,
        )

    filter_response = itemsearch(
        message["column"], message["search_input"], message["pagenr"], message["limit"]
    )

    return json.loads(filter_response), 200


@flask.route("/listqueuepage", methods=["POST"])
def list_queue_page():
    # DB-Logik entfernt. Diese Funktion muss nun die Kafka-Queue abfragen.
    response = queuepage()

    return jsonify({"data": response, "message": "Queue data sent to frontend!"})


@flask.route("/listqueuesearch", methods=["POST"])
def list_queue_search():
    if request.form.get("message"):
        message = request.form.get("message")
        message = json.loads(message)
    else:
        return (
            jsonify({"internal_code": 500, "message": "message is a required field."}),
            400,
        )

    response = queuesearch(message)

    return jsonify(
        {"status": response, "message": "Queue searched data sent to frontend!"}
    )


@flask.route("/editaddress", methods=["POST"])
def edit_address():
    try:
        if request.form.get("message"):
            message = request.form.get("message")
            message = json.loads(message)
        else:
            return (
                jsonify(
                    {"internal_code": 500, "message": "message is a required field."}
                ),
                400,
            )

        response = editaddress(message)

        if isinstance(response, int):
            return (
                jsonify(
                    {
                        "custaddress": message["custaddress"],
                        "message": "address_edited",
                        "addressid": message["addressid"],
                        "status": True,
                    }
                ),
                200,
            )
        else:
            return (
                jsonify(
                    {
                        "error": response,
                        "message": "address_edit_failed",
                        "status": False,
                    }
                ),
                500,
            )
    except Exception as error:
        exc_type, exc_obj, exc_tb = sys.exc_info()
        response = {
            "error_line": exc_tb.tb_lineno,
            "traceback": traceback.format_exc(chain=True),
            "message": str(error),
            "status": 400,
        }
        io_notify(str(response))
        return jsonify(response), 400


@flask.route("/updateinvoices", methods=["POST"])
def update_invoices():
    # Diese Logik muss die Proffix API nutzen
    response = updateinvoices()
    print(response)

    if "successfully" in response[0]:
        return jsonify({"message": "invoices_updated", "status": True}), 200
    else:
        return (
            jsonify(
                {
                    "message": "updating_invoices_failed",
                    "error": f"{response[2]}",
                    "status": False,
                }
            ),
            500,
        )


@flask.route("/importaddresses", methods=["POST"])
def importaddr():
    try:
        # Diese Logik muss die Proffix API nutzen
        import_address()
    except Exception as err:
        return (
            jsonify(
                {"error": str(err), "message": "import_addresses_failed", "status": False}
            ),
            500,
        )

    return jsonify({"message": "addresses_imported", "status": True}), 200


@flask.route("/createinvoiceid", methods=["POST"])
def generateinvoicenumber():
    message_json = ""
    if request.form.get("message"):
        message = request.form.get("message")
        if type(message) == dict:
            message = str(message)
            message = message.replace("'", '"')
        if type(message) != dict:
            message_json = json.loads(message)
        else:
            message_json = message
    try:
        invoice_id = generate_invoice_number(message_json)
    except Exception as err:
        return (
            jsonify(
                {
                    "error": str(err),
                    "message": "Unale to generate Inovoice id",
                    "status": False,
                }
            ),
            500,
        )
    logging.info("invoice_id is %s", invoice_id)
    return (
        jsonify(
            {
                "message": "Invoice id generated",
                "status": True,
                "invoice_id": invoice_id,
            }
        ),
        200,
    )


@flask.route('/dashboard', methods=['POST'])
def dashboard():
    response_data = {}

    if request.form.get('currency'):
        currency = request.form.get('currency')
        try:
            # Diese Logik muss die Proffix API nutzen
            invoice_data = {
                "open_invoices": post_open_invoices(currency),
                "top_invoices": get_top_invoices(currency)
            }
            response_data = {
                "message": "Invoice data retrieved successfully",
                "status": True,
                "data": invoice_data
            }
            status_code = 200
        except Exception as err:
            logging.error("Error retrieving invoice data: %s", err)
            response_data = {
                "error": str(err),
                "message": "Unable to retrieve invoice data",
                "status": False
            }
            status_code = 500
    else:
        try:
            # Diese Logik muss die Proffix API nutzen
            result = {
                "cards": get_dash_cards(),
                "revenue": get_revenue_per_month(),
            }
            response_data = {
                "message": "Dashboard data retrieved successfully",
                "status": True,
                "data": result
            }
            status_code = 200
        except Exception as err:
            logging.error("Error retrieving dashboard data: %s", err)
            response_data = {
                "error": str(err),
                "message": "Unable to retrieve dashboard data",
                "status": False
            }
            status_code = 500

    return jsonify(response_data), status_code

# --- 4. Start der Anwendung ---
if __name__ == '__main__':
    logging.info(f"Starting Flask app on port 9500 with log level {LOGLEVEL}")
    flask.run(host='0.0.0.0', port=9500)
    