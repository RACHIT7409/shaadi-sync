"""End-to-end API tests against a local fake AWS (moto): no real AWS calls."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

boto3 = pytest.importorskip("boto3")
moto = pytest.importorskip("moto")

SAMPLES = os.path.join(os.path.dirname(__file__), "..", "..", "samples")
REGION = "ap-southeast-2"


@pytest.fixture()
def api(monkeypatch):
    for k, v in {"AWS_ACCESS_KEY_ID": "test", "AWS_SECRET_ACCESS_KEY": "test",
                 "AWS_DEFAULT_REGION": REGION, "AWS_REGION": REGION,
                 "TABLE_NAME": "baithak-test", "BUCKET_NAME": "baithak-uploads-test",
                 "SOLVER_FUNCTION_NAME": "solver"}.items():
        monkeypatch.setenv(k, v)
    with moto.mock_aws():
        ddb = boto3.client("dynamodb", region_name=REGION)
        ddb.create_table(
            TableName="baithak-test", BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": n, "AttributeType": "S"}
                                  for n in ("PK", "SK", "GSI1PK", "GSI1SK")],
            KeySchema=[{"AttributeName": "PK", "KeyType": "HASH"},
                       {"AttributeName": "SK", "KeyType": "RANGE"}],
            GlobalSecondaryIndexes=[{
                "IndexName": "GSI1",
                "KeySchema": [{"AttributeName": "GSI1PK", "KeyType": "HASH"},
                              {"AttributeName": "GSI1SK", "KeyType": "RANGE"}],
                "Projection": {"ProjectionType": "ALL"}}])
        boto3.client("s3", region_name=REGION).create_bucket(
            Bucket="baithak-uploads-test",
            CreateBucketConfiguration={"LocationConstraint": REGION})

        from api import app
        from common.store import Store
        from worker.handler import run_job

        app._store = None
        calls = []

        def fake_invoke(event_id, job_id, mode):
            calls.append(job_id)
            run_job(Store(), event_id, job_id, mode)   # run inline instead of async

        monkeypatch.setattr(app, "invoke_solver", fake_invoke)

        def call(route, body=None, path=None, query=None, sub=None):
            event = {"routeKey": route, "pathParameters": path or {},
                     "queryStringParameters": query, "requestContext": {}}
            if body is not None:
                event["body"] = body if isinstance(body, str) else json.dumps(body)
            if sub:
                event["requestContext"] = {"authorizer": {"jwt": {"claims": {"sub": sub}}}}
            res = app.handler(event, None)
            return res["statusCode"], json.loads(res["body"])

        call.invocations = calls
        yield call


def sample(n):
    with open(os.path.join(SAMPLES, f"guests_{n}.csv"), encoding="utf-8") as f:
        csv_text = f.read()
    with open(os.path.join(SAMPLES, f"tables_{n}.json"), encoding="utf-8") as f:
        tables = json.load(f)
    return csv_text, tables


def new_event(api, n=120):
    csv_text, tables = sample(n)
    status, body = api("POST /events", {"name": "Riya's wedding", "tables": tables})
    assert status == 201, body
    eid = body["event_id"]
    status, body = api("POST /events/{event_id}/guests/import", {"csv": csv_text},
                       path={"event_id": eid})
    assert status == 200, body
    return eid


def solve(api, eid, mode="solve"):
    status, body = api("POST /events/{event_id}/solve", {"mode": mode}, path={"event_id": eid})
    assert status == 202, body
    status, job = api("GET /events/{event_id}/jobs/{job_id}",
                      path={"event_id": eid, "job_id": body["job_id"]})
    assert status == 200
    return job


# --------------------------------------------------------------- happy path

def test_full_flow_solve_late_rsvp_replan_and_find(api):
    eid = new_event(api, 120)
    job = solve(api, eid)
    assert job["status"] == "done", job.get("result")
    assert job["result"]["plan_version"] == 1

    status, plan = api("GET /events/{event_id}/plan", path={"event_id": eid})
    assert status == 200 and plan["version"] == 1 and not plan["out_of_date"]
    seated = sum(len(t["guests"]) for t in plan["tables"])
    assert seated == 120

    # Late RSVP: a family of 3, one kept apart from an existing guest.
    status, ev = api("GET /events/{event_id}", path={"event_id": eid})
    someone = ev["guests"][10]["name"]
    status, body = api("POST /events/{event_id}/guests", {"guests": [
        {"name": "Kamla Devi", "group": "Late family", "elderly": True},
        {"name": "Suresh Late", "group": "Late family", "keep_apart": [someone]},
        {"name": "Tinku Late", "group": "Late family"},
    ]}, path={"event_id": eid})
    assert status == 201, body
    status, plan = api("GET /events/{event_id}/plan", path={"event_id": eid})
    assert plan["out_of_date"] and len(plan["unseated"]) == 3

    job = solve(api, eid, "replan")
    assert job["status"] == "done" and job["result"]["mode"] == "replan", job
    assert job["result"]["moved"] <= 5
    status, plan = api("GET /events/{event_id}/plan", path={"event_id": eid})
    assert plan["version"] == 2 and not plan["unseated"]

    status, found = api("GET /find", query={"event_id": eid, "q": "kamla"})
    assert status == 200 and found["matches"][0]["name"] == "Kamla Devi"
    assert found["matches"][0]["table"].startswith("Table")


def test_list_events_for_owner(api):
    new_event(api, 30)
    status, body = api("GET /events")
    assert status == 200 and len(body["events"]) == 1


# ------------------------------------------------------------ bad input

def test_bad_tables_are_rejected(api):
    status, body = api("POST /events", {"name": "X", "tables": [{"name": "T", "capacity": 0}]})
    assert status == 400 and body["errors"]
    status, body = api("POST /events", {"name": "", "tables": []})
    assert status == 400


def test_bad_csv_saves_nothing(api):
    _, tables = sample(30)
    _, body = api("POST /events", {"name": "X", "tables": tables})
    eid = body["event_id"]
    status, body = api("POST /events/{event_id}/guests/import",
                       {"csv": "name,group\nAsha,Sharma\n"}, path={"event_id": eid})
    assert status == 400 and any(e["code"] == "missing_column" for e in body["errors"])
    _, ev = api("GET /events/{event_id}", path={"event_id": eid})
    assert ev["guests"] == []


def test_invalid_json_body(api):
    status, body = api("POST /events", "{not json")
    assert status == 400 and "valid JSON" in body["error"]


def test_late_rsvp_with_duplicate_name_is_rejected(api):
    eid = new_event(api, 30)
    _, ev = api("GET /events/{event_id}", path={"event_id": eid})
    status, body = api("POST /events/{event_id}/guests",
                       {"guests": [{"name": ev["guests"][0]["name"]}]}, path={"event_id": eid})
    assert status == 400 and any(e["code"] == "duplicate_name" for e in body["errors"])


def test_unknown_route_and_event(api):
    assert api("GET /nope")[0] == 404
    assert api("GET /events/{event_id}", path={"event_id": "missing"})[0] == 404


# -------------------------------------------------------- jobs and plans

def test_solve_needs_guests(api):
    _, tables = sample(30)
    _, body = api("POST /events", {"name": "X", "tables": tables})
    status, body = api("POST /events/{event_id}/solve", {}, path={"event_id": body["event_id"]})
    assert status == 400


def test_second_solve_while_running_is_refused(api):
    from api import app
    eid = new_event(api, 30)
    app.store().start_job(eid, "solve")              # a job is "running"
    status, body = api("POST /events/{event_id}/solve", {}, path={"event_id": eid})
    assert status == 409


def test_hall_full_job_is_infeasible_and_old_plan_kept(api):
    eid = new_event(api, 30)
    assert solve(api, eid)["status"] == "done"
    _, ev = api("GET /events/{event_id}", path={"event_id": eid})
    spare = ev["seats"] - len(ev["guests"])
    extra = [{"name": f"Extra Guest {i}"} for i in range(spare + 2)]
    assert api("POST /events/{event_id}/guests", {"guests": extra}, path={"event_id": eid})[0] == 201
    job = solve(api, eid, "replan")
    assert job["status"] == "infeasible"
    assert "2 seats short" in job["result"]["reasons"][0]
    _, plan = api("GET /events/{event_id}/plan", path={"event_id": eid})
    assert plan["version"] == 1                       # old plan untouched


def test_new_feud_and_pin_are_respected(api):
    eid = new_event(api, 120)
    solve(api, eid)
    _, plan = api("GET /events/{event_id}/plan", path={"event_id": eid})
    table = next(t for t in plan["tables"] if len(t["guests"]) >= 2)
    a, b = table["guests"][0]["guest_id"], table["guests"][1]["guest_id"]
    assert api("POST /events/{event_id}/keep-apart", {"guest_a": a, "guest_b": b},
               path={"event_id": eid})[0] == 200
    assert api("PUT /events/{event_id}/guests/{guest_id}/pin", {"table_id": table["table_id"]},
               path={"event_id": eid, "guest_id": a})[0] == 200
    job = solve(api, eid, "replan")
    assert job["status"] == "done", job.get("result")
    _, plan = api("GET /events/{event_id}/plan", path={"event_id": eid})
    where = {g["guest_id"]: t["table_id"] for t in plan["tables"] for g in t["guests"]}
    assert where[a] == table["table_id"] and where[b] != where[a]


def test_cancellation(api):
    eid = new_event(api, 30)
    solve(api, eid)
    _, ev = api("GET /events/{event_id}", path={"event_id": eid})
    gid = ev["guests"][3]["guest_id"]
    assert api("DELETE /events/{event_id}/guests/{guest_id}",
               path={"event_id": eid, "guest_id": gid})[0] == 200
    job = solve(api, eid, "replan")
    assert job["status"] == "done", job.get("result")
    assert job["result"]["moved"] == 0


def test_add_table_when_hall_is_full(api):
    eid = new_event(api, 30)
    _, ev = api("GET /events/{event_id}", path={"event_id": eid})
    tables = [{k: t[k] for k in ("table_id", "name", "capacity", "warm", "accessible", "location")}
              for t in ev["tables"]]
    tables.append({"name": "Extra table", "capacity": 8, "warm": False, "accessible": False})
    status, body = api("PUT /events/{event_id}/tables", {"tables": tables}, path={"event_id": eid})
    assert status == 200 and len(body["tables"]) == len(tables)


# ---------------------------------------------------------------- privacy

def test_other_organiser_cannot_see_event(api):
    eid = new_event(api, 30)
    assert api("GET /events/{event_id}", path={"event_id": eid}, sub="someone-else")[0] == 404


def test_find_needs_three_letters_and_a_plan(api):
    eid = new_event(api, 30)
    assert api("GET /find", query={"event_id": eid, "q": "as"})[0] == 400
    assert api("GET /find", query={"event_id": eid, "q": "asha"})[0] == 404
    solve(api, eid)
    status, body = api("GET /find", query={"event_id": eid, "q": "a"})
    assert status == 400
    status, body = api("GET /find", query={"event_id": eid, "q": "sharma"})
    assert status == 200 and len(body["matches"]) <= 5
    assert set(body["matches"][0]) == {"name", "table"}


def test_upload_url_and_import_from_s3(api):
    _, tables = sample(30)
    _, body = api("POST /events", {"name": "X", "tables": tables})
    eid = body["event_id"]
    status, up = api("POST /events/{event_id}/upload-url", {}, path={"event_id": eid})
    assert status == 200 and up["key"].startswith(f"uploads/{eid}/")
    csv_text, _ = sample(30)
    boto3.client("s3", region_name=REGION).put_object(
        Bucket="baithak-uploads-test", Key=up["key"], Body=csv_text.encode())
    status, body = api("POST /events/{event_id}/guests/import", {"key": up["key"]},
                       path={"event_id": eid})
    assert status == 200 and body["guests"] == 30
    status, body = api("POST /events/{event_id}/guests/import", {"key": "uploads/other/x.csv"},
                       path={"event_id": eid})
    assert status == 400


def test_late_rsvp_errors_point_at_the_new_guest(api):
    eid = new_event(api, 30)
    _, ev = api("GET /events/{event_id}", path={"event_id": eid})
    status, body = api("POST /events/{event_id}/guests", {"guests": [
        {"name": "Fresh Guest"},
        {"name": ev["guests"][0]["name"]},
        {"name": "Third Guest", "keep_apart": ["Nobody Here"]},
    ]}, path={"event_id": eid})
    assert status == 400
    rows = {(e["row"], e["code"]) for e in body["errors"]}
    assert rows == {(2, "duplicate_name"), (3, "unknown_guest")}


def test_config_is_public(api, monkeypatch):
    monkeypatch.setenv("COGNITO_CLIENT_ID", "abc123")
    status, body = api("GET /config")
    assert status == 200 and body["user_pool_client_id"] == "abc123"


def test_login_required_when_cognito_is_on(api, monkeypatch):
    monkeypatch.setenv("COGNITO_CLIENT_ID", "abc123")
    assert api("GET /events")[0] == 401
    status, body = api("POST /events", {"name": "Mine", "tables": [{"name": "T1", "capacity": 8, "warm": True, "accessible": False}]},
                       sub="user-a")
    assert status == 201
    eid = body["event_id"]
    assert api("GET /events/{event_id}", path={"event_id": eid}, sub="user-a")[0] == 200
    assert api("GET /events/{event_id}", path={"event_id": eid}, sub="user-b")[0] == 404
    _, mine = api("GET /events", sub="user-a")
    _, theirs = api("GET /events", sub="user-b")
    assert len(mine["events"]) == 1 and theirs["events"] == []
