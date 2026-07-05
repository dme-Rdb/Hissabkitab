import datetime

from flask import Blueprint, render_template, jsonify
from flask_login import login_required

import bigquery_client as bq
from config import TABLES

bp = Blueprint("payment", __name__, url_prefix="/payments")


@bp.route("/")
@login_required
def index():
    return render_template("payment.html")


@bp.route("/api/summary")
@login_required
def summary():
    rows = bq.read_all(TABLES["HISSAB_LEDGER"])["rows"]  # 06_Payments repurposed as the ledger
    credit = sum(float(r.get("Amount") or 0) for r in rows if str(r.get("Payment_Type", "")).lower() != "debit")
    debit = sum(float(r.get("Amount") or 0) for r in rows if str(r.get("Payment_Type", "")).lower() == "debit")
    return jsonify({"credit": credit, "debit": debit, "net": credit - debit, "count": len(rows)})
