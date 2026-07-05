import datetime

from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required

import bigquery_client as bq
from config import TABLES

bp = Blueprint("hissab", __name__, url_prefix="/hissab")


@bp.route("/")
@login_required
def index():
    return render_template("hissab.html")


@bp.route("/api/summary")
@login_required
def summary():
    rows = bq.read_all(TABLES["TRIP_MASTER"])["rows"]
    freight = sum(float(r.get("Freight") or 0) for r in rows)
    expense = sum(float(r.get("Loading Unloading Expense") or 0) for r in rows)
    gp = sum(float(r.get("GP") or 0) for r in rows)
    advance = sum(float(r.get("Driver Advance") or 0) for r in rows)
    return jsonify({"freight": freight, "expense": expense, "gp": gp, "advance": advance, "trips": len(rows)})


@bp.route("/api/ledger-entry", methods=["POST"])
@login_required
def create_ledger_entry():
    """Credit/Debit billing entry, with the mandatory Payload-ID validation
    from the original spec when isBillingEntry is true."""
    body = request.get_json(force=True)
    record, is_billing, payload_keys_csv = body["record"], body.get("isBillingEntry"), body.get("payloadKeysCsv", "")

    if is_billing:
        keys = [k.strip() for k in payload_keys_csv.split(",") if k.strip()]
        if not keys:
            return jsonify({"success": False, "error": "Enter at least one Payload ID."})
        known = {r["Enquiry Payload Key"] for r in bq.read_all(TABLES["ENQUIRY_PAYLOAD"])["rows"]}
        missing = [k for k in keys if k not in known]
        if missing:
            return jsonify({"success": False, "error": "Unknown Payload ID(s): " + ", ".join(missing)})
        record["Invoice_No"] = record.get("Invoice_No") or f"INV-{int(datetime.datetime.utcnow().timestamp()*1000)}"
        record["Remarks"] = (record.get("Remarks") or "") + f" [Payload IDs: {', '.join(keys)}]"

    record["Payment_Key"] = f"HSB-{int(datetime.datetime.utcnow().timestamp()*1000)}"
    record["Payment_Date"] = record.get("Payment_Date") or datetime.date.today().isoformat()
    record["Billing Entry"] = "Yes" if is_billing else "No"
    record["Payload Keys"] = payload_keys_csv if is_billing else ""
    return jsonify(bq.add_record(TABLES["HISSAB_LEDGER"], record))
