"""masters.py — 12_Master_Dropdown equivalent helpers (City|State|Market Group|Employee Name|Employee Email)."""
import bigquery_client as bq
from config import TABLES


def _dropdown_rows():
    return bq.read_all(TABLES["MASTER_DROPDOWN"])["rows"]


def _distinct_column(column):
    seen, out = set(), []
    for r in _dropdown_rows():
        v = r.get(column)
        if v and v not in seen:
            seen.add(v)
            out.append(v)
    return out


def get_city_list():
    return _distinct_column("City")


def get_market_group_list():
    return _distinct_column("Market Group")


def get_employee_list():
    return _distinct_column("Employee Name")


def get_state_for_city(city):
    for r in _dropdown_rows():
        if str(r.get("City", "")).lower() == str(city or "").lower():
            return r.get("State", "")
    return ""


def get_employee_email(employee_name):
    for r in _dropdown_rows():
        if str(r.get("Employee Name", "")).lower() == str(employee_name or "").lower():
            return r.get("Employee Email", "")
    return ""


def get_client_list():
    seen, out = set(), []
    for r in bq.read_all(TABLES["CUSTOMER_MASTER"])["rows"]:
        v = r.get("Client_Name")
        if v and v not in seen:
            seen.add(v)
            out.append(v)
    return out
