"""DynamoDB access for Baithak. One table, items grouped by event.

PK = EVENT#<event_id>
  SK = META            name, owner, created_at, plan_seq, current_plan,
                       active_job, active_since
  SK = TABLE#<id>      one item per table
  SK = GUEST#<id>      one item per guest (keep_apart = guest ids, pinned_table)
  SK = PLAN#<00001>    a saved seating plan (assignment + result JSON)
  SK = JOB#<id>        a solve / re-plan job and its outcome
META items also carry GSI1PK = OWNER#<owner>, GSI1SK = created_at so an
organiser can list their events.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from .models import Guest, Table

STALE_JOB_SECONDS = 120


class Conflict(Exception):
    """A write lost a race (another job running, or the plan changed)."""


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _pk(event_id: str) -> str:
    return f"EVENT#{event_id}"


def _int(v, default=0) -> int:
    return int(v) if isinstance(v, (int, Decimal)) else default


def table_to_item(event_id: str, t: Table, order: int) -> dict:
    return {"PK": _pk(event_id), "SK": f"TABLE#{t.table_id}", "table_id": t.table_id,
            "name": t.name, "capacity": t.capacity, "warm": t.warm,
            "accessible": t.accessible, "location": t.location, "order": order}


def item_to_table(item: dict) -> Table:
    return Table(item["table_id"], item["name"], _int(item["capacity"]),
                 bool(item.get("warm")), bool(item.get("accessible")), item.get("location", ""))


def guest_to_item(event_id: str, g: Guest, pinned_table: str | None = None, order: int = 0) -> dict:
    item = {"PK": _pk(event_id), "SK": f"GUEST#{g.guest_id}", "guest_id": g.guest_id,
            "name": g.name, "group": g.group, "elderly": g.elderly,
            "wheelchair": g.wheelchair, "keep_apart": list(g.keep_apart),
            "preferred_location": g.preferred_location, "order": order}
    if pinned_table:
        item["pinned_table"] = pinned_table
    return item


def item_to_guest(item: dict) -> Guest:
    return Guest(item["guest_id"], item["name"], item.get("group", ""),
                 bool(item.get("elderly")), bool(item.get("wheelchair")),
                 list(item.get("keep_apart", [])), item.get("preferred_location", ""))


class Store:
    def __init__(self, table_name: str | None = None, dynamodb=None):
        self.table_name = table_name or os.environ["TABLE_NAME"]
        resource = dynamodb or boto3.resource("dynamodb")
        self.table = resource.Table(self.table_name)
        self.client = self.table.meta.client

    # ----------------------------------------------------------- reading
    def _query_all(self, event_id: str, prefix: str | None = None) -> list[dict]:
        cond = Key("PK").eq(_pk(event_id))
        if prefix:
            cond = cond & Key("SK").begins_with(prefix)
        items, kwargs = [], {"KeyConditionExpression": cond}
        while True:
            page = self.table.query(**kwargs)
            items.extend(page["Items"])
            if "LastEvaluatedKey" not in page:
                return items
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]

    def get_meta(self, event_id: str) -> dict | None:
        return self.table.get_item(Key={"PK": _pk(event_id), "SK": "META"}).get("Item")

    def load_event(self, event_id: str) -> dict | None:
        """Meta, tables, guests and pins in one query (no plans or jobs)."""
        items = [i for i in self._query_all(event_id)
                 if not i["SK"].startswith(("PLAN#", "JOB#"))]
        meta = next((i for i in items if i["SK"] == "META"), None)
        if meta is None:
            return None
        tables = sorted((i for i in items if i["SK"].startswith("TABLE#")),
                        key=lambda i: _int(i.get("order")))
        guests = sorted((i for i in items if i["SK"].startswith("GUEST#")),
                        key=lambda i: (_int(i.get("order")), i["guest_id"]))
        return {
            "meta": meta,
            "tables": [item_to_table(i) for i in tables],
            "guests": [item_to_guest(i) for i in guests],
            "pins": {i["guest_id"]: i["pinned_table"] for i in guests if i.get("pinned_table")},
        }

    def list_events(self, owner: str) -> list[dict]:
        page = self.table.query(IndexName="GSI1",
                                KeyConditionExpression=Key("GSI1PK").eq(f"OWNER#{owner}"),
                                ScanIndexForward=False, Limit=50)
        return [{"event_id": i["event_id"], "name": i["name"], "created_at": i["created_at"]}
                for i in page["Items"]]

    # ----------------------------------------------------------- events
    def create_event(self, name: str, owner: str, tables: list[Table]) -> str:
        event_id = uuid.uuid4().hex[:10]
        created = now_iso()
        with self.table.batch_writer() as batch:
            batch.put_item(Item={"PK": _pk(event_id), "SK": "META", "event_id": event_id,
                                 "name": name, "owner": owner, "created_at": created,
                                 "plan_seq": 0, "current_plan": 0,
                                 "GSI1PK": f"OWNER#{owner}", "GSI1SK": created})
            for n, t in enumerate(tables):
                batch.put_item(Item=table_to_item(event_id, t, n))
        return event_id

    def replace_tables(self, event_id: str, tables: list[Table]) -> None:
        old = self._query_all(event_id, "TABLE#")
        keep = {f"TABLE#{t.table_id}" for t in tables}
        with self.table.batch_writer() as batch:
            for item in old:
                if item["SK"] not in keep:
                    batch.delete_item(Key={"PK": item["PK"], "SK": item["SK"]})
            for n, t in enumerate(tables):
                batch.put_item(Item=table_to_item(event_id, t, n))
        # Pins to tables that no longer exist are dropped.
        for item in self._query_all(event_id, "GUEST#"):
            if item.get("pinned_table") and f"TABLE#{item['pinned_table']}" not in keep:
                self.set_pin(event_id, item["guest_id"], None)

    # ----------------------------------------------------------- guests
    def replace_guests(self, event_id: str, guests: list[Guest]) -> None:
        """A new guest list replaces the old one; the old plan no longer applies."""
        old = self._query_all(event_id, "GUEST#")
        with self.table.batch_writer() as batch:
            for item in old:
                batch.delete_item(Key={"PK": item["PK"], "SK": item["SK"]})
            for n, g in enumerate(guests):
                batch.put_item(Item=guest_to_item(event_id, g, order=n))
        self.table.update_item(Key={"PK": _pk(event_id), "SK": "META"},
                               UpdateExpression="SET current_plan = :z",
                               ExpressionAttributeValues={":z": 0})

    def put_guests(self, event_id: str, guests: list[Guest], pins: dict[str, str],
                   start_order: int = 0) -> None:
        with self.table.batch_writer() as batch:
            for n, g in enumerate(guests):
                batch.put_item(Item=guest_to_item(event_id, g, pins.get(g.guest_id),
                                                  order=start_order + n))

    def remove_guest(self, event_id: str, guest_id: str, guests: list[Guest]) -> None:
        self.table.delete_item(Key={"PK": _pk(event_id), "SK": f"GUEST#{guest_id}"})
        for g in guests:
            if guest_id in g.keep_apart:
                self.table.update_item(
                    Key={"PK": _pk(event_id), "SK": f"GUEST#{g.guest_id}"},
                    UpdateExpression="SET keep_apart = :k",
                    ConditionExpression="attribute_exists(SK)",
                    ExpressionAttributeValues={":k": [x for x in g.keep_apart if x != guest_id]})

    def set_keep_apart(self, event_id: str, a: Guest, b: Guest) -> None:
        for g, other in ((a, b), (b, a)):
            ids = list(dict.fromkeys(list(g.keep_apart) + [other.guest_id]))
            self.table.update_item(
                Key={"PK": _pk(event_id), "SK": f"GUEST#{g.guest_id}"},
                UpdateExpression="SET keep_apart = :k",
                ConditionExpression="attribute_exists(SK)",
                ExpressionAttributeValues={":k": ids})

    def set_pin(self, event_id: str, guest_id: str, table_id: str | None) -> None:
        key = {"PK": _pk(event_id), "SK": f"GUEST#{guest_id}"}
        if table_id:
            self.table.update_item(Key=key, UpdateExpression="SET pinned_table = :t",
                                   ConditionExpression="attribute_exists(SK)",
                                   ExpressionAttributeValues={":t": table_id})
        else:
            self.table.update_item(Key=key, UpdateExpression="REMOVE pinned_table",
                                   ConditionExpression="attribute_exists(SK)")

    # ------------------------------------------------------------- jobs
    def start_job(self, event_id: str, mode: str) -> str:
        """Claim the event for one job. Raises Conflict if one is already running."""
        job_id = uuid.uuid4().hex[:12]
        now = int(time.time())
        try:
            self.table.update_item(
                Key={"PK": _pk(event_id), "SK": "META"},
                UpdateExpression="SET active_job = :j, active_since = :n",
                ConditionExpression="attribute_exists(SK) AND (attribute_not_exists(active_job)"
                                    " OR active_since < :stale)",
                ExpressionAttributeValues={":j": job_id, ":n": now,
                                           ":stale": now - STALE_JOB_SECONDS})
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise Conflict("A solve is already running for this event.") from exc
            raise
        self.table.put_item(Item={"PK": _pk(event_id), "SK": f"JOB#{job_id}", "job_id": job_id,
                                  "mode": mode, "status": "running", "created_at": now_iso()})
        return job_id

    def finish_job(self, event_id: str, job_id: str, status: str, result: dict) -> None:
        self.table.update_item(
            Key={"PK": _pk(event_id), "SK": f"JOB#{job_id}"},
            UpdateExpression="SET #s = :s, result_json = :r, finished_at = :f",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":s": status, ":r": json.dumps(result), ":f": now_iso()})
        try:
            self.table.update_item(
                Key={"PK": _pk(event_id), "SK": "META"},
                UpdateExpression="REMOVE active_job, active_since",
                ConditionExpression="active_job = :j",
                ExpressionAttributeValues={":j": job_id})
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise

    def get_job(self, event_id: str, job_id: str) -> dict | None:
        item = self.table.get_item(Key={"PK": _pk(event_id), "SK": f"JOB#{job_id}"}).get("Item")
        if item is None:
            return None
        out = {"job_id": item["job_id"], "mode": item["mode"], "status": item["status"],
               "created_at": item["created_at"], "finished_at": item.get("finished_at")}
        if item.get("result_json"):
            out["result"] = json.loads(item["result_json"])
        return out

    # ------------------------------------------------------------ plans
    def save_plan(self, event_id: str, base_plan: int, plan_seq: int, mode: str,
                  assignment: dict[str, str], result: dict) -> int:
        """Save a plan as the next version, only if nobody saved one meanwhile.

        The table resource's client converts Python values to DynamoDB types
        itself, so plain values are passed here.
        """
        version = plan_seq + 1
        plan_item = {"PK": _pk(event_id), "SK": f"PLAN#{version:05d}", "version": version,
                     "mode": mode, "created_at": now_iso(), "assignment": assignment,
                     "result_json": json.dumps(result)}
        try:
            self.client.transact_write_items(TransactItems=[
                {"Put": {"TableName": self.table_name,
                         "Item": plan_item,
                         "ConditionExpression": "attribute_not_exists(SK)"}},
                {"Update": {"TableName": self.table_name,
                            "Key": {"PK": _pk(event_id), "SK": "META"},
                            "UpdateExpression": "SET plan_seq = :v, current_plan = :v",
                            "ConditionExpression": "plan_seq = :seq AND current_plan = :base",
                            "ExpressionAttributeValues": {":v": version, ":seq": plan_seq,
                                                          ":base": base_plan}}},
            ])
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "TransactionCanceledException":
                raise Conflict("The plan changed while this job was running.") from exc
            raise
        return version

    def get_plan(self, event_id: str, version: int) -> dict | None:
        if not version:
            return None
        item = self.table.get_item(
            Key={"PK": _pk(event_id), "SK": f"PLAN#{version:05d}"}).get("Item")
        if item is None:
            return None
        return {"version": _int(item["version"]), "mode": item["mode"],
                "created_at": item["created_at"], "assignment": dict(item["assignment"]),
                "result": json.loads(item["result_json"])}
