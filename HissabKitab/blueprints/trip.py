import datetime
import random
import uuid

from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user

import bigquery_client as bq
from config import TABLES

bp = Blueprint("trip", __name__, url_prefix="/trip")


@bp.route("/")
@login_required
def index():
    # ?payload=ENQ-0001-01 pre-fills the allocation form — this is the landing
    # spot for the new "Allocate to Trip" button on the Enquiry payload panel.
    preselect_payload = request.args.get("payload", "")
    return render_template("trip.html", preselect_payload=preselect_payload)


@bp.route("/api/vehicle-list")
@login_required
def vehicle_list():
    rows = bq.read_all(TABLES["VEHICLE_MASTER"])["rows"]
    return jsonify([r["Vehicle No"] for r in rows if r.get("Vehicle No")])


@bp.route("/api/open-requirements")
@login_required
def open_requirements():
    rows = bq.read_all(TABLES["ENQUIRY_PAYLOAD"])["rows"]
    return jsonify([r for r in rows if str(r.get("Truck/Carrier_Status", "")).lower() != "complete"])


def _refresh_payload_status(payload_key):
    payload_rows = bq.read_all(TABLES["ENQUIRY_PAYLOAD"])["rows"]
    payload = next((r for r in payload_rows if r.get("Enquiry Payload Key") == payload_key), None)
    if not payload:
        return
    required = float(payload.get("Number of Carrier/Trucks Required") or 1)
    maps = bq.find_many(TABLES["TRIP_PAYLOAD_MAP"], "Enquiry Payload Key", payload_key)
    allocated = sum(float(m.get("Allocated_Quantity") or 0) for m in maps)
    status = "Pending" if allocated <= 0 else ("Partial Allotment" if allocated < required else "Complete")
    bq.update_record(TABLES["ENQUIRY_PAYLOAD"], payload["_id"], {"Truck/Carrier_Status": status})


@bp.route("/api/allocate", methods=["POST"])
@login_required
def allocate():
    body = request.get_json(force=True)
    trip_fields, allocations = body.get("trip", {}), body.get("allocations", [])
    if not allocations:
        return jsonify({"success": False, "error": "Select at least one payload to allocate."})

    trip_key = trip_fields.get("Trip Key")
    row_id = trip_fields.get("_id")
    now = datetime.datetime.utcnow().isoformat()

    if not trip_key:
        trip_key = f"TRP-{int(datetime.datetime.utcnow().timestamp() * 1000)}"
        trip_fields["Trip Key"] = trip_key
        trip_fields["Date"] = trip_fields.get("Date") or now[:10]
        trip_fields["Sync Status"] = trip_fields.get("Sync Status") or "New"
        res = bq.add_record(TABLES["TRIP_MASTER"], trip_fields)
        row_id = res["id"]
    else:
        bq.update_record(TABLES["TRIP_MASTER"], row_id, trip_fields)

    for item in allocations:
        bq.add_record(TABLES["TRIP_PAYLOAD_MAP"], {
            "Trip Key": trip_key,
            "Enquiry Payload Key": item["payloadKey"],
            "Allocated_Quantity": item.get("qty", 1),
            "Created_By": current_user.email,
            "Created_Timestamp": now,
        })
        _refresh_payload_status(item["payloadKey"])

    return jsonify({"success": True, "tripKey": trip_key, "id": row_id})


@bp.route("/api/remove-allocation", methods=["POST"])
@login_required
def remove_allocation():
    body = request.get_json(force=True)
    bq.delete_record(TABLES["TRIP_PAYLOAD_MAP"], body["mapId"])
    _refresh_payload_status(body["payloadKey"])
    return jsonify({"success": True})


@bp.route("/api/allocations-for-trip/<trip_key>")
@login_required
def allocations_for_trip(trip_key):
    return jsonify(bq.find_many(TABLES["TRIP_PAYLOAD_MAP"], "Trip Key", trip_key))


@bp.route("/api/allocations-for-payload/<payload_key>")
@login_required
def allocations_for_payload(payload_key):
    return jsonify(bq.find_many(TABLES["TRIP_PAYLOAD_MAP"], "Enquiry Payload Key", payload_key))
