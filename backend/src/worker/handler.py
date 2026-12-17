"""Solver Lambda: runs one solve or re-plan job, invoked asynchronously by the API."""
from __future__ import annotations

import traceback

from common.models import Event
from common.store import Conflict, Store
from solver import replan, solve

MAX_BUDGET_S = 20.0


def _budget(context) -> float:
    if context is None:
        return MAX_BUDGET_S
    remaining = context.get_remaining_time_in_millis() / 1000
    return max(3.0, min(MAX_BUDGET_S, remaining - 15))


def run_job(store: Store, event_id: str, job_id: str, mode: str, context=None) -> None:
    try:
        loaded = store.load_event(event_id)
        if loaded is None:
            store.finish_job(event_id, job_id, "failed", {"error": "Event not found."})
            return
        meta = loaded["meta"]
        plan_seq = int(meta.get("plan_seq", 0))
        current = int(meta.get("current_plan", 0))
        event = Event(event_id, meta["name"], loaded["guests"], loaded["tables"])

        previous = store.get_plan(event_id, current) if mode == "replan" and current else None
        used_mode = "replan" if previous else "solve"
        if previous:
            result = replan(event, previous["assignment"], loaded["pins"],
                            time_budget_s=_budget(context))
        else:
            result = solve(event, loaded["pins"], time_budget_s=_budget(context))

        if not result.ok:
            store.finish_job(event_id, job_id, "infeasible",
                             {"mode": used_mode, "reasons": result.reasons})
            return
        version = store.save_plan(
            event_id, current, plan_seq, used_mode, result.assignment,
            {"score": result.score, "unmet": result.unmet, "moved": result.moved,
             "stats": result.stats})
        store.finish_job(event_id, job_id, "done",
                         {"mode": used_mode, "plan_version": version,
                          "score": result.score, "moved": len(result.moved)})
    except Conflict as exc:
        store.finish_job(event_id, job_id, "failed", {"error": str(exc)})
    except Exception:  # never leave a job stuck in "running"
        traceback.print_exc()
        store.finish_job(event_id, job_id, "failed",
                         {"error": "The solver hit an unexpected error. Please try again."})


def handler(event, context):
    run_job(Store(), event["event_id"], event["job_id"], event.get("mode", "solve"), context)
    return {"ok": True}
