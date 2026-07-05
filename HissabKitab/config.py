"""
config.py
Central configuration. Mirrors the old Code.gs CONFIG + SHEET_NAMES + ENUMS block,
but pointed at BigQuery tables instead of Sheet tabs.
"""
import os
import tempfile

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _resolve_google_credentials() -> str:
    raw_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if raw_json:
        if os.path.exists(raw_json):
            return raw_json
        fd, path = tempfile.mkstemp(prefix="gcp-creds-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(raw_json)
        return path
    return os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-production")

    # ---- BigQuery ----
    GCP_PROJECT_ID = os.environ.get("GCP_PROJECT_ID", "")
    BQ_DATASET = os.environ.get("BQ_DATASET", "hissabkitab")
    BQ_LOCATION = os.environ.get("BQ_LOCATION", "asia-south1")
    # Path to a service-account JSON key, OR leave unset to use Application
    # Default Credentials (e.g. when running on Cloud Run / GCE / gcloud auth).
    GOOGLE_APPLICATION_CREDENTIALS = _resolve_google_credentials()
    if GOOGLE_APPLICATION_CREDENTIALS and not os.path.isabs(GOOGLE_APPLICATION_CREDENTIALS):
        GOOGLE_APPLICATION_CREDENTIALS = os.path.abspath(
            os.path.join(BASE_DIR, GOOGLE_APPLICATION_CREDENTIALS)
        )
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = GOOGLE_APPLICATION_CREDENTIALS

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


# ====== TABLE MAP (was SHEET_NAMES in Code.gs) ===============================
# key -> BigQuery table name (unqualified; dataset is prefixed by bigquery_client)
TABLES = {
    "ENQUIRY_MASTER": "enquiry_master",
    "ENQUIRY_PAYLOAD": "enquiry_payload",
    "TRIP_MASTER": "trip_master_daily_register",
    "FREIGHT": "freight",
    "HPCL": "hpcl",
    "HISSAB_LEDGER": "hissab_ledger",
    "GEOTRACKER": "geotracker",
    "FASTTAG": "fasttag",
    "VEHICLE_MASTER": "vehicle_master",
    "CUSTOMER_MASTER": "customer_master",
    "CUSTOMER_CHILD": "customer_child",
    "MASTER_DROPDOWN": "master_dropdown",
    "TRIP_PAYLOAD_MAP": "trip_payload_map",
    "GEOCODE_CACHE": "geocode_cache",
    "USERS": "users",  # new: front-end auth / role table
}

# ====== ENUM / PICKLIST CONSTANTS (unchanged from Code.gs) ===================
ENUMS = {
    "ENQUIRY_STATUS": ["Pending", "Searching from Market", "Allotted from RDB", "Allotted from Market",
                        "Partial Allotment", "Complete", "Lost", "Not Relevant"],
    "PAYLOAD_STATUS": ["Pending", "Searching from Market", "Allotted from Market", "Partial Allotment",
                        "Complete", "Lost", "Not Relevant"],
    "ENQUIRY_SOURCE": ["Website", "Walk-In", "Call", "Referral", "Whatsapp", "Email"],
    "PAYLOAD_TYPE": ["Small Tractors", "Medium Tractors", "Big Tractors", "Cars", "Other Machineries"],
    "CARRIER_TYPE": ["Car Carrier", "Flat Bed"],
    "CARRIER_VARIANT": ["32 ft", "40 Ft", "44 ft", "45 Ft", "55 Ft", "Car Carrier", "Chassis Carrier"],
    "DIMENSION_TYPE": ["ODC", "Normal"],
    "HISSAB_TYPE": ["Credit", "Debit"],
}

# ====== ROLES ==================================================================
ROLES = ["admin", "user"]

# Nav groups for the top bar (replaces the old sidebar sections).
NAV_GROUPS = [
    {
        "label": "Sales & Operations",
        "items": [
            {"tab": "dashboard", "label": "Dashboard", "endpoint": "dashboard.index", "icon": "&#9632;"},
            {"tab": "enquiry", "label": "Enquiry Master", "endpoint": "enquiry.index", "icon": "&#9993;"},
            {"tab": "trip", "label": "Trip Register", "endpoint": "trip.index", "icon": "&#128666;"},
            {"tab": "hissab", "label": "Hissab (Trip P&L)", "endpoint": "hissab.index", "icon": "&#8377;"},
            {"tab": "payment", "label": "Payments", "endpoint": "payment.index", "icon": "&#128179;"},
        ],
    },
    {
        "label": "Data Imports",
        "items": [
            {"tab": "geotracker", "label": "Geotracker", "endpoint": "imports.geotracker", "icon": "&#128205;"},
            {"tab": "fasttag", "label": "FastTag", "endpoint": "imports.fasttag", "icon": "&#128663;"},
            {"tab": "hpcl", "label": "HPCL Fuel", "endpoint": "imports.hpcl", "icon": "&#9981;"},
        ],
    },
    {
        "label": "Masters",
        "items": [
            {"tab": "vehiclemaster", "label": "Vehicle Master", "endpoint": "vehicle.index", "icon": "&#128666;"},
            {"tab": "customermaster", "label": "Customer Master", "endpoint": "customer.index", "icon": "&#128100;"},
        ],
    },
    {
        "label": "Admin",
        "admin_only": True,
        "items": [
            {"tab": "users", "label": "Users & Roles", "endpoint": "auth.users_admin", "icon": "&#128273;"},
        ],
    },
]
