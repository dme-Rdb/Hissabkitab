from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user

import bigquery_client as bq
from config import TABLES

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@login_required
def index():
    return render_template("dashboard.html")


@bp.route("/api/dashboard/stats")
@login_required
def stats():
    """Mirrors getEnums()'s KPI block from Code.gs."""
    enq = bq.read_all(TABLES["ENQUIRY_MASTER"])["rows"]
    payload = bq.read_all(TABLES["ENQUIRY_PAYLOAD"])["rows"]
    trips = bq.read_all(TABLES["TRIP_MASTER"])["rows"]
    vehicles = bq.read_all(TABLES["VEHICLE_MASTER"])["rows"]
    customers = bq.read_all(TABLES["CUSTOMER_MASTER"])["rows"]
    ledger = bq.read_all(TABLES["HISSAB_LEDGER"])["rows"]

    open_statuses = {"Pending", "Searching from Market", "Allotted from RDB",
                     "Allotted from Market", "Partial Allotment"}
    open_enquiries = sum(1 for r in enq if r.get("Status") in open_statuses)
    lost_enquiries = sum(1 for r in enq if r.get("Status") == "Lost")
    completed_enquiries = sum(1 for r in enq if r.get("Status") == "Complete")
    pending_payloads = sum(1 for r in payload if str(r.get("Truck/Carrier_Status", "")).lower() != "complete")

    total_freight = sum(float(r.get("Freight") or 0) for r in trips)
    total_gp = sum(float(r.get("GP") or 0) for r in trips)
    total_credit = sum(float(r.get("Amount") or 0) for r in ledger if str(r.get("Payment_Type", "")).lower() != "debit")
    total_debit = sum(float(r.get("Amount") or 0) for r in ledger if str(r.get("Payment_Type", "")).lower() == "debit")

    return jsonify({
        "user": current_user.email,
        "role": current_user.role,
        "enquiries": len(enq),
        "openEnquiries": open_enquiries,
        "lostEnquiries": lost_enquiries,
        "completedEnquiries": completed_enquiries,
        "payloads": len(payload),
        "pendingPayloads": pending_payloads,
        "trips": len(trips),
        "vehicles": len(vehicles),
        "customers": len(customers),
        "totalFreight": total_freight,
        "totalGP": total_gp,
        "totalCredit": total_credit,
        "totalDebit": total_debit,
        "netOutstanding": total_credit - total_debit,
    })
