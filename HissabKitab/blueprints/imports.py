from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required

import bigquery_client as bq
from config import TABLES

bp = Blueprint("imports", __name__, url_prefix="/imports")

IMPORT_MODULES = {
    "geotracker": {"table_key": "GEOTRACKER", "title": "Geotracker", "source": "07_geotracker",
                   "filter_columns": ["Vehicle"], "date_column": None},
    "fasttag": {"table_key": "FASTTAG", "title": "FastTag", "source": "08_fasttag",
                "filter_columns": ["Licence Plate No", "Activity"], "date_column": "Transaction Date Time"},
    "hpcl": {"table_key": "HPCL", "title": "HPCL Fuel", "source": "05_hpcl",
             "filter_columns": ["Vehicle No./Card Identifier", "Product", "Status"], "date_column": "Txn Date"},
}


@bp.route("/geotracker")
@login_required
def geotracker():
    return render_template("imports.html", module="geotracker", meta=IMPORT_MODULES["geotracker"])


@bp.route("/fasttag")
@login_required
def fasttag():
    return render_template("imports.html", module="fasttag", meta=IMPORT_MODULES["fasttag"])


@bp.route("/hpcl")
@login_required
def hpcl():
    return render_template("imports.html", module="hpcl", meta=IMPORT_MODULES["hpcl"])


@bp.route("/api/<module>/upload", methods=["POST"])
@login_required
def upload(module):
    if module not in IMPORT_MODULES:
        return jsonify({"success": False, "error": "Unknown import module"}), 404
    body = request.get_json(force=True)
    headers, rows_2d = body.get("headers", []), body.get("rows", [])
    table = TABLES[IMPORT_MODULES[module]["table_key"]]
    return jsonify(bq.bulk_append(table, headers, rows_2d))


@bp.route("/api/fasttag/summary-by-vehicle")
@login_required
def fasttag_summary():
    rows = bq.read_all(TABLES["FASTTAG"])["rows"]
    out = {}
    for r in rows:
        v = r.get("Licence Plate No") or "Unknown"
        out[v] = out.get(v, 0) + float(r.get("Amount(DR)") or 0)
    return jsonify(out)


@bp.route("/api/hpcl/summary-by-vehicle")
@login_required
def hpcl_summary():
    rows = bq.read_all(TABLES["HPCL"])["rows"]
    out = {}
    for r in rows:
        v = r.get("Vehicle No./Card Identifier") or "Unknown"
        out[v] = out.get(v, 0) + float(r.get("Amount") or 0)
    return jsonify(out)
