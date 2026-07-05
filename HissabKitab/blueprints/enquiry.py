import datetime
import uuid

from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user

import bigquery_client as bq
import masters
import geo
from config import TABLES, ENUMS

bp = Blueprint("enquiry", __name__, url_prefix="/enquiry")


@bp.route("/")
@login_required
def index():
    return render_template("enquiry.html")


@bp.route("/api/form-meta")
@login_required
def form_meta():
    return jsonify({
        "enums": ENUMS,
        "cities": masters.get_city_list(),
        "marketGroups": masters.get_market_group_list(),
        "employees": masters.get_employee_list(),
        "clients": masters.get_client_list(),
    })


@bp.route("/api/contacts-for-client")
@login_required
def contacts_for_client():
    client_name = request.args.get("client", "")
    customers = bq.read_all(TABLES["CUSTOMER_MASTER"])["rows"]
    cust = next((r for r in customers if r.get("Client_Name") == client_name), None)
    if not cust:
        return jsonify({"customerId": "", "contacts": []})
    contacts = bq.find_many(TABLES["CUSTOMER_CHILD"], "Client_ID", cust["Client_ID"])
    return jsonify({
        "customerId": cust["Client_ID"],
        "contacts": [{"name": c.get("Contact Name"), "phone": c.get("Contact Mobile01"),
                      "email": c.get("Contact Email01")} for c in contacts],
    })


def _generate_enquiry_number():
    existing = bq.read_all(TABLES["ENQUIRY_MASTER"])["rows"]
    return f"ENQ-{len(existing) + 1:04d}"


def _fill_payload_derived_fields(p, header, enq_key, enq_number, seq):
    now = datetime.datetime.utcnow().isoformat()
    p["EnqSubKey"] = str(uuid.uuid4())
    p["Enquiry Payload Key"] = f"{enq_number}-{seq:02d}"
    p["Enq Key"] = enq_key
    p["Created_By"] = current_user.email
    p["Created_Timestamp"] = now
    p["Last Edit TimeStamp"] = now
    p["Enquiry_Number"] = enq_number
    p["Sales Person"] = header.get("Sales Person")
    p["Enquiry Source"] = header.get("Enquiry Source")
    p["Customer_ID"] = header.get("Customer_ID")
    p["Client Name"] = header.get("Client Name")
    p["Contact Person"] = header.get("Contact Person")
    p["Phone Number"] = header.get("Phone Number")
    p["Email"] = header.get("Email")
    p["Pickup State"] = masters.get_state_for_city(p.get("Pickup City"))
    p["Drop State"] = masters.get_state_for_city(p.get("Drop City"))
    p["Pickup_Location"] = ", ".join(filter(None, [p.get("Pickup City"), p["Pickup State"]]))
    p["Drop_Location"] = ", ".join(filter(None, [p.get("Drop City"), p["Drop State"]]))
    dt = geo.calc_distance_and_tat(p["Pickup_Location"], p["Drop_Location"])
    p["Distance"] = dt["distanceKm"]
    p["TAT_In Days"] = dt["tatDays"]
    p["Truck/Carrier_Status"] = p.get("Truck/Carrier_Status") or "Pending"
    return p


@bp.route("/api/create-full", methods=["POST"])
@login_required
def create_full():
    body = request.get_json(force=True)
    header, payloads = body.get("header", {}), body.get("payloads", [])
    if not payloads:
        return jsonify({"success": False, "error": "At least one payload (vehicle requirement) is required."})

    enq_key = str(uuid.uuid4())
    enq_number = _generate_enquiry_number()
    now = datetime.datetime.utcnow().isoformat()

    header["Enq Key"] = enq_key
    header["Enquiry_Number"] = enq_number
    header["Created By"] = current_user.email
    header["Created Timestamp"] = now
    header["Last Edit Date"] = now
    header["Status"] = header.get("Status") or "Pending"
    header["Sales Person_Email"] = masters.get_employee_email(header.get("Sales Person"))
    bq.add_record(TABLES["ENQUIRY_MASTER"], header)

    for idx, p in enumerate(payloads, start=1):
        _fill_payload_derived_fields(p, header, enq_key, enq_number, idx)
        bq.add_record(TABLES["ENQUIRY_PAYLOAD"], p)

    return jsonify({"success": True, "enqKey": enq_key, "enquiryNumber": enq_number})


@bp.route("/api/update-header/<row_id>", methods=["POST"])
@login_required
def update_header(row_id):
    header = request.get_json(force=True)
    header["Last Edit Date"] = datetime.datetime.utcnow().isoformat()
    if header.get("Sales Person"):
        header["Sales Person_Email"] = masters.get_employee_email(header["Sales Person"])
    return jsonify(bq.update_record(TABLES["ENQUIRY_MASTER"], row_id, header))


@bp.route("/api/add-payload", methods=["POST"])
@login_required
def add_payload():
    body = request.get_json(force=True)
    enq_key, enq_number, header, p = body["enqKey"], body["enqNumber"], body["header"], body["payload"]
    existing_for_enq = len(bq.find_many(TABLES["ENQUIRY_PAYLOAD"], "Enq Key", enq_key))
    _fill_payload_derived_fields(p, header, enq_key, enq_number, existing_for_enq + 1)
    return jsonify(bq.add_record(TABLES["ENQUIRY_PAYLOAD"], p))


@bp.route("/api/update-payload/<row_id>", methods=["POST"])
@login_required
def update_payload(row_id):
    p = request.get_json(force=True)
    p["Last Edit TimeStamp"] = datetime.datetime.utcnow().isoformat()
    if p.get("Pickup City"):
        p["Pickup State"] = masters.get_state_for_city(p["Pickup City"])
    if p.get("Drop City"):
        p["Drop State"] = masters.get_state_for_city(p["Drop City"])
    if p.get("Pickup City") and p.get("Drop City"):
        p["Pickup_Location"] = ", ".join(filter(None, [p.get("Pickup City"), p.get("Pickup State")]))
        p["Drop_Location"] = ", ".join(filter(None, [p.get("Drop City"), p.get("Drop State")]))
        dt = geo.calc_distance_and_tat(p["Pickup_Location"], p["Drop_Location"])
        p["Distance"], p["TAT_In Days"] = dt["distanceKm"], dt["tatDays"]
    return jsonify(bq.update_record(TABLES["ENQUIRY_PAYLOAD"], row_id, p))


@bp.route("/api/payloads-for-enquiry/<enq_key>")
@login_required
def payloads_for_enquiry(enq_key):
    return jsonify(bq.find_many(TABLES["ENQUIRY_PAYLOAD"], "Enq Key", enq_key))


@bp.route("/api/open-payloads")
@login_required
def open_payloads():
    """Unallotted/partial payloads — powers the Trip allocation picker AND the
    new 'Allocate to Trip' button on each payload row here."""
    rows = bq.read_all(TABLES["ENQUIRY_PAYLOAD"])["rows"]
    return jsonify([r for r in rows if str(r.get("Truck/Carrier_Status", "")).lower() != "complete"])


@bp.route("/api/validate-payload-keys")
@login_required
def validate_payload_keys():
    keys = [k.strip() for k in request.args.get("keys", "").split(",") if k.strip()]
    if not keys:
        return jsonify({"valid": False, "error": "Enter at least one Payload ID."})
    known = {r["Enquiry Payload Key"] for r in bq.read_all(TABLES["ENQUIRY_PAYLOAD"])["rows"]}
    missing = [k for k in keys if k not in known]
    if missing:
        return jsonify({"valid": False, "error": "Unknown Payload ID(s): " + ", ".join(missing)})
    return jsonify({"valid": True, "keys": keys})
