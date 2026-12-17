"""Adding late RSVPs by re-running the full guest-list validation.

Existing guests and new rows are written into one CSV and checked by
validate_guest_csv, so a late guest obeys exactly the same rules as an
uploaded one (unique names, known keep-apart names, valid flags).
"""
from __future__ import annotations

import csv
import io
import uuid

from .models import Guest
from .validation import MAX_GUESTS, ValidationIssue, ValidationResult, validate_guest_csv

COLUMNS = ["guest_id", "name", "group", "elderly", "wheelchair", "keep_apart",
           "preferred_location"]


def _yes(value: bool) -> str:
    return "yes" if value else "no"


def merge_new_guests(existing: list[Guest], rows: list) -> tuple[list[Guest], list[Guest], list[ValidationIssue]]:
    """Return (all guests, new guests, errors). Errors use 1-based new-row numbers."""
    errors: list[ValidationIssue] = []
    if not isinstance(rows, list) or not rows:
        return [], [], [ValidationIssue(None, "guests", "empty", "Send at least one new guest.")]
    if len(existing) + len(rows) > MAX_GUESTS:
        return [], [], [ValidationIssue(None, "guests", "too_many_rows",
                                        f"An event can have at most {MAX_GUESTS} guests.")]

    names = {g.guest_id: g.name for g in existing}
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(COLUMNS)
    for g in existing:
        writer.writerow([g.guest_id, g.name, g.group, _yes(g.elderly), _yes(g.wheelchair),
                         ";".join(names[x] for x in g.keep_apart if x in names),
                         g.preferred_location])
    new_ids = []
    for n, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            errors.append(ValidationIssue(n, "guest", "invalid_guest", "Each guest must be an object."))
            continue
        apart = row.get("keep_apart", "")
        if isinstance(apart, list):
            apart = ";".join(str(x) for x in apart)
        gid = f"L{uuid.uuid4().hex[:8]}"
        new_ids.append(gid)
        writer.writerow([gid, str(row.get("name", "")), str(row.get("group", "")),
                         _flag(row.get("elderly")), _flag(row.get("wheelchair")),
                         str(apart), str(row.get("preferred_location", ""))])
    if errors:
        return [], [], errors

    result: ValidationResult = validate_guest_csv(buf.getvalue())
    if not result.ok:
        offset = len(existing) + 1          # header line + existing rows
        mapped, seen = [], set()
        for e in result.errors:
            if not e.row or e.row <= offset:
                continue                    # the same problem is reported on the new row
            row = e.row - offset            # 1-based number of the new guest
            message = e.message
            if e.code == "duplicate_name":
                message = "A guest with this name is already on the list. Add a surname or initial."
            if (row, e.code, message) not in seen:
                seen.add((row, e.code, message))
                mapped.append(ValidationIssue(row, e.column, e.code, message))
        if not mapped:                      # should not happen, but never hide an error
            mapped = list(result.errors)
        return [], [], mapped
    new_set = set(new_ids)
    return result.data, [g for g in result.data if g.guest_id in new_set], []


def _flag(value) -> str:
    if isinstance(value, bool):
        return _yes(value)
    return "" if value is None else str(value)
