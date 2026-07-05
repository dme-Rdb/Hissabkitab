"""
table_api.py
Generic REST surface over bigquery_client's engine — this is what
static/js/datatable.js calls instead of google.script.run.queryData(...) etc.
Only whitelisted table keys are exposed, so the client can't query arbitrary
BigQuery tables.
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user

import bigquery_client as bq
from auth import role_required
from config import TABLES

bp = Blueprint("table_api", __name__, url_prefix="/api/table")

# Tables writable by plain "user" role (everything else needs admin).
USER_WRITABLE = {"ENQUIRY_MASTER", "ENQUIRY_PAYLOAD", "TRIP_MASTER", "TRIP_PAYLOAD_MAP",
                  "HISSAB_LEDGER", "CUSTOMER_MASTER", "CUSTOMER_CHILD"}


def _table_name(key):
    if key not in TABLES:
        return None
    return TABLES[key]


def _check_write(key):
    if current_user.is_admin:
        return True
    return key in USER_WRITABLE


@bp.route("/<key>/query", methods=["POST"])
@login_required
def query(key):
    table = _table_name(key)
    if not table:
        return jsonify({"error": "Unknown table"}), 404
    options = request.get_json(force=True) or {}
    return jsonify(bq.query_data(table, options))


@bp.route("/<key>/distinct/<column>")
@login_required
def distinct(key, column):
    table = _table_name(key)
    if not table:
        return jsonify({"error": "Unknown table"}), 404
    return jsonify(bq.get_distinct_values(table, column))


@bp.route("/<key>/add", methods=["POST"])
@login_required
def add(key):
    table = _table_name(key)
    if not table or not _check_write(key):
        return jsonify({"success": False, "error": "Not permitted"}), 403
    record = request.get_json(force=True) or {}
    return jsonify(bq.add_record(table, record))


@bp.route("/<key>/update/<row_id>", methods=["POST"])
@login_required
def update(key, row_id):
    table = _table_name(key)
    if not table or not _check_write(key):
        return jsonify({"success": False, "error": "Not permitted"}), 403
    record = request.get_json(force=True) or {}
    return jsonify(bq.update_record(table, row_id, record))


@bp.route("/<key>/delete/<row_id>", methods=["POST"])
@login_required
@role_required("admin")
def delete(key, row_id):
    table = _table_name(key)
    if not table:
        return jsonify({"error": "Unknown table"}), 404
    return jsonify(bq.delete_record(table, row_id))
