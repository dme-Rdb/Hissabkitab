"""
bigquery_client.py

This is the BigQuery equivalent of the "GENERIC SHEET ENGINE" section of the
old Code.gs. Every blueprint calls into these functions instead of re-writing
pagination/search/CRUD per module, exactly like the Apps Script version.

Row-identity note: Google Sheets used the physical row number (`_row`) as the
handle for update/delete. BigQuery tables have no row number, so every table
carries a generated UUID primary key column called `_id`, which plays the same
role `_row` used to play. Client code (JS) that used to send `_row` now sends
`_id`.
"""
import datetime
import os
import uuid
from typing import Any, Dict, List, Optional

from google.api_core.exceptions import NotFound
from google.cloud import bigquery
from flask import current_app

_client: Optional[bigquery.Client] = None


def get_client() -> bigquery.Client:
    global _client
    if _client is None:
        project = current_app.config.get("GCP_PROJECT_ID") or None
        location = current_app.config.get("BQ_LOCATION") or os.environ.get("BQ_LOCATION") or "asia-south1"
        _client = bigquery.Client(project=project, location=location)
    return _client


def _fq(table_name: str) -> str:
    """Fully-qualified `project.dataset.table` (or `dataset.table` if project
    comes from ADC)."""
    dataset = current_app.config["BQ_DATASET"]
    project = current_app.config.get("GCP_PROJECT_ID")
    return f"{project}.{dataset}.{table_name}" if project else f"{dataset}.{table_name}"


def get_table_schema(table_name: str) -> List[str]:
    """Column names for a table, in schema order (mirrors reading header row 1)."""
    client = get_client()
    table = client.get_table(_fq(table_name))
    return [f.name for f in table.schema]


def ensure_table(table_name: str, schema_fields: List[bigquery.SchemaField]) -> None:
    """Create a table if it does not already exist, or recreate it if it has an incomplete schema."""
    client = get_client()
    table_id = _fq(table_name)
    try:
        existing_table = client.get_table(table_id)
    except NotFound:
        table = bigquery.Table(table_id, schema=schema_fields)
        client.create_table(table)
        return

    required_names = {field.name for field in schema_fields}
    existing_names = {field.name for field in existing_table.schema}
    if required_names.issubset(existing_names):
        return

    client.delete_table(table_id, not_found_ok=True)
    table = bigquery.Table(table_id, schema=schema_fields)
    client.create_table(table)


def _to_jsonable(v: Any) -> Any:
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.isoformat()
    return v


def read_all(table_name: str) -> Dict[str, Any]:
    """Full-table read, mirrors readSheet_(). Small/medium master tables only —
    for anything large prefer query_data() which pushes filters into SQL."""
    client = get_client()
    headers = get_table_schema(table_name)
    query = f"SELECT * FROM `{_fq(table_name)}`"
    rows = [dict(r.items()) for r in client.query(query).result()]
    for r in rows:
        for k, v in r.items():
            r[k] = _to_jsonable(v)
    return {"headers": headers, "rows": rows, "table": table_name}


def query_data(table_name: str, options: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generic paginated/searched/filtered/sorted read. Mirrors queryData() in
    Code.gs almost field-for-field.

    options = {
      page, pageSize,
      search: 'free text',
      filters: {ColumnName: 'value', ...},
      dateColumn, dateFrom, dateTo,
      sortBy, sortDir
    }
    """
    client = get_client()
    headers = get_table_schema(table_name)

    where_clauses = []
    params: List[bigquery.ScalarQueryParameter] = []

    search = options.get("search")
    if search:
        like_clauses = [f"LOWER(CAST(`{h}` AS STRING)) LIKE @search" for h in headers]
        where_clauses.append("(" + " OR ".join(like_clauses) + ")")
        params.append(bigquery.ScalarQueryParameter("search", "STRING", f"%{search.lower()}%"))

    filters = options.get("filters") or {}
    for i, (col, val) in enumerate(filters.items()):
        if val in (None, ""):
            continue
        pname = f"filt{i}"
        where_clauses.append(f"CAST(`{col}` AS STRING) = @{pname}")
        params.append(bigquery.ScalarQueryParameter(pname, "STRING", str(val)))

    date_col = options.get("dateColumn")
    if date_col and (options.get("dateFrom") or options.get("dateTo")):
        if options.get("dateFrom"):
            where_clauses.append(f"DATE(`{date_col}`) >= @dateFrom")
            params.append(bigquery.ScalarQueryParameter("dateFrom", "DATE", options["dateFrom"]))
        if options.get("dateTo"):
            where_clauses.append(f"DATE(`{date_col}`) <= @dateTo")
            params.append(bigquery.ScalarQueryParameter("dateTo", "DATE", options["dateTo"]))

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    sort_by = options.get("sortBy")
    sort_dir = "DESC" if str(options.get("sortDir", "")).lower() == "desc" else "ASC"
    order_sql = f"ORDER BY `{sort_by}` {sort_dir}" if sort_by and sort_by in headers else ""

    page = int(options.get("page") or 1)
    page_size = int(options.get("pageSize") or 25)
    offset = (page - 1) * page_size

    count_query = f"SELECT COUNT(*) AS total FROM `{_fq(table_name)}` {where_sql}"
    job_config = bigquery.QueryJobConfig(query_parameters=params)
    total = list(client.query(count_query, job_config=job_config).result())[0]["total"]

    data_query = (
        f"SELECT * FROM `{_fq(table_name)}` {where_sql} {order_sql} "
        f"LIMIT {page_size} OFFSET {offset}"
    )
    rows = [dict(r.items()) for r in client.query(data_query, job_config=job_config).result()]
    for r in rows:
        for k, v in r.items():
            r[k] = _to_jsonable(v)

    return {
        "headers": headers,
        "rows": rows,
        "total": total,
        "page": page,
        "pageSize": page_size,
        "totalPages": max(1, -(-total // page_size)),
    }


def get_distinct_values(table_name: str, column: str) -> List[str]:
    client = get_client()
    query = (
        f"SELECT DISTINCT `{column}` AS v FROM `{_fq(table_name)}` "
        f"WHERE `{column}` IS NOT NULL AND CAST(`{column}` AS STRING) != '' "
        f"ORDER BY v"
    )
    return [str(r["v"]) for r in client.query(query).result()]


def _parameter_type_and_value(value: Any) -> tuple[str, Any]:
    if value is None:
        return "STRING", None
    if isinstance(value, bool):
        return "BOOL", value
    if isinstance(value, int) and not isinstance(value, bool):
        return "INT64", value
    if isinstance(value, float):
        return "FLOAT64", value
    return "STRING", str(value)


def _insert_via_query(table_name: str, record: Dict[str, Any]) -> None:
    client = get_client()
    columns = list(record.keys())
    placeholders = [f"@p{i}" for i in range(len(columns))]
    quoted_columns = [f"`{col.replace('`', '``')}`" for col in columns]
    query = (
        f"INSERT INTO `{_fq(table_name).replace('`', '``')}` "
        f"({', '.join(quoted_columns)}) VALUES ({', '.join(placeholders)})"
    )
    params: List[bigquery.ScalarQueryParameter] = []
    for i, col in enumerate(columns):
        ptype, pvalue = _parameter_type_and_value(record[col])
        params.append(bigquery.ScalarQueryParameter(f"p{i}", ptype, pvalue))
    job_config = bigquery.QueryJobConfig(query_parameters=params)
    client.query(query, job_config=job_config).result()


def add_record(table_name: str, record: Dict[str, Any]) -> Dict[str, Any]:
    """Inserts a new row. Auto-generates `_id` if not supplied (the BigQuery
    analogue of appendRow() + returning the new row number)."""
    record = dict(record)
    record.setdefault("_id", str(uuid.uuid4()))
    _insert_via_query(table_name, record)
    return {"success": True, "id": record["_id"]}


def update_record(table_name: str, row_id: str, record: Dict[str, Any]) -> Dict[str, Any]:
    """Updates a row identified by `_id` (the BigQuery analogue of the old
    `_row` sheet-row handle)."""
    client = get_client()
    set_clauses = []
    params = [bigquery.ScalarQueryParameter("id", "STRING", row_id)]
    for i, (col, val) in enumerate(record.items()):
        if col == "_id":
            continue
        pname = f"v{i}"
        set_clauses.append(f"`{col}` = @{pname}")
        params.append(bigquery.ScalarQueryParameter(pname, "STRING", None if val is None else str(val)))
    if not set_clauses:
        return {"success": True}
    query = f"UPDATE `{_fq(table_name)}` SET {', '.join(set_clauses)} WHERE `_id` = @id"
    client.query(query, job_config=bigquery.QueryJobConfig(query_parameters=params)).result()
    return {"success": True}


def delete_record(table_name: str, row_id: str) -> Dict[str, Any]:
    client = get_client()
    query = f"DELETE FROM `{_fq(table_name)}` WHERE `_id` = @id"
    params = [bigquery.ScalarQueryParameter("id", "STRING", row_id)]
    client.query(query, job_config=bigquery.QueryJobConfig(query_parameters=params)).result()
    return {"success": True}


def bulk_append(table_name: str, headers: List[str], rows_2d: List[List[Any]]) -> Dict[str, Any]:
    """Bulk import — used by Geotracker/FastTag/HPCL excel-upload modules."""
    records = []
    for row in rows_2d:
        rec = {h: (row[i] if i < len(row) else "") for i, h in enumerate(headers)}
        rec["_id"] = str(uuid.uuid4())
        records.append(rec)
    for record in records:
        _insert_via_query(table_name, record)
    return {"success": True, "inserted": len(records)}


def find_one(table_name: str, column: str, value: Any) -> Optional[Dict[str, Any]]:
    client = get_client()
    query = f"SELECT * FROM `{_fq(table_name)}` WHERE `{column}` = @val LIMIT 1"
    params = [bigquery.ScalarQueryParameter("val", "STRING", str(value))]
    result = list(client.query(query, job_config=bigquery.QueryJobConfig(query_parameters=params)).result())
    if not result:
        return None
    row = dict(result[0].items())
    for k, v in row.items():
        row[k] = _to_jsonable(v)
    return row


def find_many(table_name: str, column: str, value: Any) -> List[Dict[str, Any]]:
    client = get_client()
    query = f"SELECT * FROM `{_fq(table_name)}` WHERE `{column}` = @val"
    params = [bigquery.ScalarQueryParameter("val", "STRING", str(value))]
    rows = [dict(r.items()) for r in client.query(query, job_config=bigquery.QueryJobConfig(query_parameters=params)).result()]
    for r in rows:
        for k, v in r.items():
            r[k] = _to_jsonable(v)
    return rows
