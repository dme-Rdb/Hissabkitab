import datetime

from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user

import bigquery_client as bq
from config import TABLES

bp = Blueprint("customer", __name__, url_prefix="/customers")


@bp.route("/")
@login_required
def index():
    return render_template("customer.html")


@bp.route("/api/create", methods=["POST"])
@login_required
def create():
    record = request.get_json(force=True)
    now = datetime.datetime.utcnow().isoformat()
    record["Client Creation TimeStamp"] = now
    record["Client Creation User Email"] = current_user.email
    record["Last Edited On"] = now
    record.setdefault("Client_ID", f"CUST-{int(datetime.datetime.utcnow().timestamp() * 1000)}")
    record["Status"] = record.get("Status") or "Active"
    return jsonify(bq.add_record(TABLES["CUSTOMER_MASTER"], record))


@bp.route("/api/update/<row_id>", methods=["POST"])
@login_required
def update(row_id):
    record = request.get_json(force=True)
    record["Last Edited On"] = datetime.datetime.utcnow().isoformat()
    return jsonify(bq.update_record(TABLES["CUSTOMER_MASTER"], row_id, record))


@bp.route("/api/contacts/<client_id>")
@login_required
def contacts_for_client(client_id):
    return jsonify(bq.find_many(TABLES["CUSTOMER_CHILD"], "Client_ID", client_id))


@bp.route("/api/contacts", methods=["POST"])
@login_required
def contact_create():
    record = request.get_json(force=True)
    now = datetime.datetime.utcnow().isoformat()
    record["Contact Creation TimeStamp"] = now
    record["Contact Created by"] = current_user.email
    record["Last Edited On"] = now
    record["ContactID"] = f"CT-{int(datetime.datetime.utcnow().timestamp() * 1000)}"
    return jsonify(bq.add_record(TABLES["CUSTOMER_CHILD"], record))
