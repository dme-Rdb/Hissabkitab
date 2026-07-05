"""
auth.py
Front-end user auth with admin/user roles.

Note on storage: for a real deployment, prefer a low-latency store (Cloud SQL,
Firestore, or even a local SQLite) for the `users` table, since BigQuery's
per-query latency (~200ms-1s) makes it a mediocre fit for auth lookups on every
request. It's kept in BigQuery here for consistency with the rest of the data
model and because volumes are small (dozens of staff accounts), but this is the
one table you may want to move first if login feels slow.
"""
import uuid
from functools import wraps

from flask import abort
from flask_login import LoginManager, UserMixin, current_user
from google.api_core.exceptions import NotFound
from google.cloud import bigquery
from werkzeug.security import check_password_hash, generate_password_hash

import bigquery_client as bq
from config import TABLES

login_manager = LoginManager()
login_manager.login_view = "auth.login"


class User(UserMixin):
    def __init__(self, row):
        self.id = row["_id"]
        self.email = row["email"]
        self.name = row.get("name") or row["email"]
        self.role = row.get("role", "user")
        self.active = row.get("active", True)

    @property
    def is_admin(self):
        return self.role == "admin"

    def is_active_user(self):
        return bool(self.active)


def ensure_users_table():
    schema = [
        bigquery.SchemaField("_id", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("email", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("password_hash", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("name", "STRING"),
        bigquery.SchemaField("role", "STRING"),
        bigquery.SchemaField("active", "BOOL"),
    ]
    client = bq.get_client()
    table_id = bq._fq(TABLES["USERS"])

    try:
        client.get_table(table_id)
    except NotFound:
        table = bigquery.Table(table_id, schema=schema)
        client.create_table(table)

    count_query = f"SELECT COUNT(*) AS row_count FROM `{table_id}`"
    row_count = next(client.query(count_query).result())["row_count"]
    if row_count > 0:
        return

    rows = [{
        "_id": str(uuid.uuid4()),
        "email": "rdb@admin.com",
        "password_hash": generate_password_hash("1234"),
        "name": "RDB Admin",
        "role": "admin",
        "active": True,
    }]

    job_config = bigquery.LoadJobConfig(
        schema=schema,
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
    )
    load_job = client.load_table_from_json(rows, table_id, job_config=job_config)
    load_job.result()


@login_manager.user_loader
def load_user(user_id):
    ensure_users_table()
    row = bq.find_one(TABLES["USERS"], "_id", user_id)
    return User(row) if row else None


def find_user_by_email(email):
    ensure_users_table()
    return bq.find_one(TABLES["USERS"], "email", email.lower().strip())


def verify_password(user_row, password):
    return check_password_hash(user_row["password_hash"], password)


def create_user(email, password, name, role="user"):
    ensure_users_table()
    record = {
        "email": email.lower().strip(),
        "password_hash": generate_password_hash(password),
        "name": name,
        "role": role if role in ("admin", "user") else "user",
        "active": True,
    }
    return bq.add_record(TABLES["USERS"], record)


def role_required(*roles):
    """Decorator: @role_required('admin') restricts a view to that role."""
    def decorator(view_fn):
        @wraps(view_fn)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if current_user.role not in roles:
                abort(403)
            return view_fn(*args, **kwargs)
        return wrapped
    return decorator
