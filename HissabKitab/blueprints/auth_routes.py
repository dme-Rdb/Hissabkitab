from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user

import bigquery_client as bq
from auth import find_user_by_email, verify_password, User, create_user, role_required
from config import TABLES, ROLES

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        row = find_user_by_email(email)
        if not row or not verify_password(row, password) or not row.get("active", True):
            flash("Invalid email or password.", "error")
            return render_template("login.html")
        login_user(User(row))
        return redirect(request.args.get("next") or url_for("dashboard.index"))
    return render_template("login.html")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))


@bp.route("/admin/users")
@login_required
@role_required("admin")
def users_admin():
    users = bq.read_all(TABLES["USERS"])["rows"]
    return render_template("users_admin.html", users=users, roles=ROLES)


@bp.route("/admin/users", methods=["POST"])
@login_required
@role_required("admin")
def users_create():
    data = request.get_json(force=True)
    if find_user_by_email(data.get("email", "")):
        return jsonify({"success": False, "error": "A user with that email already exists."})
    create_user(data["email"], data["password"], data.get("name", ""), data.get("role", "user"))
    return jsonify({"success": True})


@bp.route("/admin/users/<user_id>/role", methods=["POST"])
@login_required
@role_required("admin")
def users_set_role(user_id):
    data = request.get_json(force=True)
    role = data.get("role")
    if role not in ROLES:
        return jsonify({"success": False, "error": "Invalid role."})
    return jsonify(bq.update_record(TABLES["USERS"], user_id, {"role": role}))


@bp.route("/admin/users/<user_id>/deactivate", methods=["POST"])
@login_required
@role_required("admin")
def users_deactivate(user_id):
    return jsonify(bq.update_record(TABLES["USERS"], user_id, {"active": False}))


@bp.route("/admin/users/<user_id>/activate", methods=["POST"])
@login_required
@role_required("admin")
def users_activate(user_id):
    return jsonify(bq.update_record(TABLES["USERS"], user_id, {"active": True}))
