"""Baithak API Lambda: routes HTTP API (payload v2) requests."""
from __future__ import annotations

import base64
import json
import os
import uuid
from decimal import Decimal

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from common.guests import merge_new_guests
from common.store import Conflict, Store
from common.validation import MAX_BYTES, validate_guest_csv, validate_tables

MAX_BODY = MAX_BYTES + 200_000
UPLOAD_URL_SECONDS = 300
FIND_MIN_CHARS = 3
FIND_MAX_RESULTS = 5

_store = None


def store() -> Store:
    global _store
    if _store is None:
        _store = Store()
    return _store


class HttpError(Exception):
    def __init__(self, status: int, message: str, errors: list | None = None):
        super().__init__(message)
        self.status, self.message, self.errors = status, message, errors or []


def _json_default(value):
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError(f"Cannot serialise {type(value).__name__}")


def respond(status: int, body: dict) -> dict:
    return {"statusCode": status, "headers": {"content-type": "application/json"},
            "body": json.dumps(body, default=_json_default, ensure_ascii=False)}


# ----------------------------------------------------------------- helpers

def owner_of(request: dict) -> str:
    """The signed-in organiser's Cognito user id (the token's 'sub' claim).

    API Gateway has already checked the token. When login is switched on
    (COGNITO_CLIENT_ID is set) a request without a user is refused, so a
    misconfigured route can never fall back to a shared owner.
    """
    claims = (request.get("requestContext", {}).get("authorizer", {})
              .get("jwt", {}).get("claims", {}))
    sub = claims.get("sub")
    if sub:
        return sub
    if os.environ.get("COGNITO_CLIENT_ID"):
        raise HttpError(401, "Please sign in again.")
    return "public"


def body_of(request: dict) -> dict:
    raw = request.get("body") or ""
    if request.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8", errors="replace")
    if len(raw) > MAX_BODY:
        raise HttpError(413, "Request body is too large.")
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        raise HttpError(400, "Request body must be valid JSON.")
    if not isinstance(data, dict):
        raise HttpError(400, "Request body must be a JSON object.")
    return data


def path(request: dict, name: str) -> str:
    return (request.get("pathParameters") or {}).get(name, "")


def meta_or_404(request: dict) -> dict:
    meta = store().get_meta(path(request, "event_id"))
    if meta is None or meta.get("owner") != owner_of(request):
        raise HttpError(404, "Event not found.")
    return meta


def loaded_or_404(request: dict) -> dict:
    meta_or_404(request)
    return store().load_event(path(request, "event_id"))


def issues(result_errors) -> list:
    return [e.to_dict() for e in result_errors]


def guest_view(g, pins) -> dict:
    return {"guest_id": g.guest_id, "name": g.name, "group": g.group,
            "elderly": g.elderly, "wheelchair": g.wheelchair,
            "keep_apart": list(g.keep_apart), "preferred_location": g.preferred_location,
            "pinned_table": pins.get(g.guest_id)}


def table_view(t) -> dict:
    return {"table_id": t.table_id, "name": t.name, "capacity": t.capacity,
            "warm": t.warm, "accessible": t.accessible, "location": t.location}


# ------------------------------------------------------------------ routes

def config(request):
    """Public settings the web app needs before anyone signs in."""
    return respond(200, {
        "region": os.environ.get("AWS_REGION", "ap-southeast-2"),
        "user_pool_client_id": os.environ.get("COGNITO_CLIENT_ID", ""),
    })


def health(request):
    store().table.load()
    return respond(200, {"status": "ok", "service": "baithak",
                         "table_status": store().table.table_status})


def list_events(request):
    return respond(200, {"events": store().list_events(owner_of(request))})


def create_event(request):
    body = body_of(request)
    name = str(body.get("name", "")).strip()
    if not name or len(name) > 100:
        raise HttpError(400, "Event name is required (up to 100 characters).")
    result = validate_tables(body.get("tables"))
    if not result.ok:
        raise HttpError(400, "The table layout has problems.", issues(result.errors))
    event_id = store().create_event(name, owner_of(request), result.data)
    return respond(201, {"event_id": event_id, "name": name,
                         "tables": [table_view(t) for t in result.data]})


def get_event(request):
    loaded = loaded_or_404(request)
    meta, pins = loaded["meta"], loaded["pins"]
    return respond(200, {
        "event_id": meta["event_id"], "name": meta["name"], "created_at": meta["created_at"],
        "current_plan": meta.get("current_plan", 0), "active_job": meta.get("active_job"),
        "tables": [table_view(t) for t in loaded["tables"]],
        "guests": [guest_view(g, pins) for g in loaded["guests"]],
        "seats": sum(t.capacity for t in loaded["tables"]),
    })


def put_tables(request):
    meta_or_404(request)
    result = validate_tables(body_of(request).get("tables"))
    if not result.ok:
        raise HttpError(400, "The table layout has problems.", issues(result.errors))
    store().replace_tables(path(request, "event_id"), result.data)
    return respond(200, {"tables": [table_view(t) for t in result.data]})


def _s3():
    region = os.environ.get("AWS_REGION", "ap-southeast-2")
    return boto3.client("s3", region_name=region,
                        endpoint_url=f"https://s3.{region}.amazonaws.com",
                        config=Config(signature_version="s3v4"))


def upload_url(request):
    meta = meta_or_404(request)
    key = f"uploads/{meta['event_id']}/{uuid.uuid4().hex}.csv"
    url = _s3().generate_presigned_url(
        "put_object",
        Params={"Bucket": os.environ["BUCKET_NAME"], "Key": key, "ContentType": "text/csv"},
        ExpiresIn=UPLOAD_URL_SECONDS)
    return respond(200, {"url": url, "key": key, "expires_in": UPLOAD_URL_SECONDS,
                         "content_type": "text/csv", "max_bytes": MAX_BYTES})


def import_guests(request):
    """Replace the guest list from an uploaded S3 file (key) or inline CSV text (csv)."""
    meta = meta_or_404(request)
    body = body_of(request)
    if body.get("key"):
        key = str(body["key"])
        if not key.startswith(f"uploads/{meta['event_id']}/"):
            raise HttpError(400, "That upload does not belong to this event.")
        s3 = boto3.client("s3")
        try:
            head = s3.head_object(Bucket=os.environ["BUCKET_NAME"], Key=key)
        except ClientError:
            raise HttpError(400, "Upload not found. It may have expired; upload again.")
        if head["ContentLength"] > MAX_BYTES:
            raise HttpError(400, "File exceeds 1 MB (1,000,000 bytes).")
        raw = s3.get_object(Bucket=os.environ["BUCKET_NAME"], Key=key)["Body"].read()
    elif isinstance(body.get("csv"), str):
        raw = body["csv"]
    else:
        raise HttpError(400, "Send either 'key' (an uploaded file) or 'csv' (the file text).")

    result = validate_guest_csv(raw)
    if not result.ok:
        raise HttpError(400, "The guest list has problems. Nothing was saved.",
                        issues(result.errors))
    loaded = store().load_event(meta["event_id"])
    seats = sum(t.capacity for t in loaded["tables"])
    store().replace_guests(meta["event_id"], result.data)
    warnings = []
    if len(result.data) > seats:
        warnings.append(f"{len(result.data)} guests but only {seats} seats. "
                        "Add tables before solving.")
    return respond(200, {"guests": len(result.data), "warnings": warnings})


def add_guests(request):
    """Late RSVPs: add guests to the existing list."""
    loaded = loaded_or_404(request)
    event_id = loaded["meta"]["event_id"]
    rows = body_of(request).get("guests")
    _, new, errors = merge_new_guests(loaded["guests"], rows)
    if errors:
        raise HttpError(400, "These guests could not be added. Nothing was saved.", issues(errors))
    # Keep-apart links may point at existing guests: save both sides.
    by_id = {g.guest_id: g for g in loaded["guests"]}
    store().put_guests(event_id, new, {}, start_order=len(loaded["guests"]))
    for g in new:
        for other_id in g.keep_apart:
            if other_id in by_id:
                store().set_keep_apart(event_id, by_id[other_id], g)
    return respond(201, {"added": [guest_view(g, {}) for g in new]})


def delete_guest(request):
    loaded = loaded_or_404(request)
    guest_id = path(request, "guest_id")
    if guest_id not in {g.guest_id for g in loaded["guests"]}:
        raise HttpError(404, "Guest not found.")
    store().remove_guest(loaded["meta"]["event_id"], guest_id, loaded["guests"])
    return respond(200, {"removed": guest_id})


def keep_apart(request):
    loaded = loaded_or_404(request)
    body = body_of(request)
    by_id = {g.guest_id: g for g in loaded["guests"]}
    a, b = by_id.get(str(body.get("guest_a"))), by_id.get(str(body.get("guest_b")))
    if a is None or b is None:
        raise HttpError(404, "Both guests must exist in this event.")
    if a.guest_id == b.guest_id:
        raise HttpError(400, "A guest cannot be kept apart from themselves.")
    store().set_keep_apart(loaded["meta"]["event_id"], a, b)
    return respond(200, {"keep_apart": [a.guest_id, b.guest_id]})


def pin_guest(request):
    loaded = loaded_or_404(request)
    guest_id = path(request, "guest_id")
    guest = next((g for g in loaded["guests"] if g.guest_id == guest_id), None)
    if guest is None:
        raise HttpError(404, "Guest not found.")
    table_id = body_of(request).get("table_id")
    if table_id is not None:
        table = next((t for t in loaded["tables"] if t.table_id == table_id), None)
        if table is None:
            raise HttpError(404, "Table not found.")
        if guest.wheelchair and not table.accessible:
            raise HttpError(400, f"{guest.name} uses a wheelchair; {table.name} is not accessible.")
        pinned_here = sum(1 for t in loaded["pins"].values() if t == table_id)
        if loaded["pins"].get(guest_id) != table_id and pinned_here >= table.capacity:
            raise HttpError(400, f"{table.name} is already full of pinned guests.")
    store().set_pin(loaded["meta"]["event_id"], guest_id, table_id)
    return respond(200, {"guest_id": guest_id, "pinned_table": table_id})


def invoke_solver(event_id: str, job_id: str, mode: str) -> None:
    boto3.client("lambda").invoke(
        FunctionName=os.environ["SOLVER_FUNCTION_NAME"], InvocationType="Event",
        Payload=json.dumps({"event_id": event_id, "job_id": job_id, "mode": mode}).encode())


def start_solve(request):
    loaded = loaded_or_404(request)
    event_id = loaded["meta"]["event_id"]
    mode = str(body_of(request).get("mode", "solve"))
    if mode not in ("solve", "replan"):
        raise HttpError(400, "mode must be 'solve' or 'replan'.")
    if not loaded["guests"]:
        raise HttpError(400, "Upload a guest list first.")
    try:
        job_id = store().start_job(event_id, mode)
    except Conflict as exc:
        raise HttpError(409, str(exc))
    try:
        invoke_solver(event_id, job_id, mode)
    except Exception as exc:
        print(f"ERROR starting solver: {exc!r}")
        store().finish_job(event_id, job_id, "failed", {"error": "Could not start the solver."})
        raise HttpError(502, "Could not start the solver. Please try again.")
    return respond(202, {"job_id": job_id, "status": "running", "mode": mode})


def get_job(request):
    meta = meta_or_404(request)
    job = store().get_job(meta["event_id"], path(request, "job_id"))
    if job is None:
        raise HttpError(404, "Job not found.")
    return respond(200, job)


def get_plan(request):
    loaded = loaded_or_404(request)
    meta = loaded["meta"]
    plan = store().get_plan(meta["event_id"], int(meta.get("current_plan", 0)))
    if plan is None:
        raise HttpError(404, "No seating plan yet. Run Solve first.")
    pins, assignment = loaded["pins"], plan["assignment"]
    seated: dict[str, list] = {t.table_id: [] for t in loaded["tables"]}
    unseated = []
    for g in loaded["guests"]:
        tid = assignment.get(g.guest_id)
        if tid in seated:
            seated[tid].append(guest_view(g, pins))
        else:
            unseated.append(guest_view(g, pins))
    current_ids = {g.guest_id for g in loaded["guests"]}
    removed = [gid for gid in assignment if gid not in current_ids]
    return respond(200, {
        "version": plan["version"], "mode": plan["mode"], "created_at": plan["created_at"],
        "tables": [dict(table_view(t), guests=seated[t.table_id]) for t in loaded["tables"]],
        "unseated": unseated,
        "out_of_date": bool(unseated or removed),
        **plan["result"],
    })


def find_seat(request):
    """Public: a guest finds their table. Returns names and table names only."""
    params = request.get("queryStringParameters") or {}
    event_id, query = params.get("event_id", ""), " ".join(params.get("q", "").split())
    if len(query) < FIND_MIN_CHARS:
        raise HttpError(400, f"Type at least {FIND_MIN_CHARS} letters of your name.")
    meta = store().get_meta(event_id)
    plan = store().get_plan(event_id, int(meta.get("current_plan", 0))) if meta else None
    if plan is None:
        raise HttpError(404, "Seating is not ready yet.")
    loaded = store().load_event(event_id)
    tables = {t.table_id: t.name for t in loaded["tables"]}
    q = query.casefold()
    matches = [{"name": g.name, "table": tables.get(plan["assignment"].get(g.guest_id), "")}
               for g in loaded["guests"]
               if q in g.name.casefold() and plan["assignment"].get(g.guest_id) in tables]
    return respond(200, {"event": meta["name"], "matches": matches[:FIND_MAX_RESULTS],
                         "more": len(matches) > FIND_MAX_RESULTS})


ROUTES = {
    "GET /config": config,
    "GET /health": health,
    "GET /events": list_events,
    "POST /events": create_event,
    "GET /events/{event_id}": get_event,
    "PUT /events/{event_id}/tables": put_tables,
    "POST /events/{event_id}/upload-url": upload_url,
    "POST /events/{event_id}/guests/import": import_guests,
    "POST /events/{event_id}/guests": add_guests,
    "DELETE /events/{event_id}/guests/{guest_id}": delete_guest,
    "PUT /events/{event_id}/guests/{guest_id}/pin": pin_guest,
    "POST /events/{event_id}/keep-apart": keep_apart,
    "POST /events/{event_id}/solve": start_solve,
    "GET /events/{event_id}/jobs/{job_id}": get_job,
    "GET /events/{event_id}/plan": get_plan,
    "GET /find": find_seat,
}


def handler(event, context):
    route = event.get("routeKey", "")
    fn = ROUTES.get(route)
    if fn is None:
        return respond(404, {"error": f"No route for {route}"})
    try:
        return fn(event)
    except HttpError as exc:
        return respond(exc.status, {"error": exc.message, "errors": exc.errors})
    except Exception as exc:  # last-resort guard: never leak a stack trace
        print(f"ERROR in {route}: {exc!r}")
        return respond(500, {"error": "Something went wrong on our side. Please try again."})
