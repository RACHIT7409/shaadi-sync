"""Pure input validators. No AWS calls or writes; callers persist only on success."""
from __future__ import annotations

import csv
import io
import json
import unicodedata
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from typing import Generic, TypeVar

from .models import Event, Guest, Table

MAX_BYTES = 1_000_000
MAX_GUESTS = 2_000
REQUIRED_GUEST_COLUMNS = frozenset({"name", "group", "elderly", "wheelchair", "keep_apart"})
OPTIONAL_GUEST_COLUMNS = frozenset({"guest_id", "preferred_location"})
TABLE_REQUIRED = frozenset({"name", "capacity", "warm", "accessible"})
TABLE_OPTIONAL = frozenset({"table_id", "location"})
T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    row: int | None
    column: str
    code: str
    message: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class ValidationResult(Generic[T]):
    data: T | None = None
    errors: list[ValidationIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors and self.data is not None

    @property
    def valid(self) -> bool:
        return self.ok

    def to_dict(self) -> dict:
        if isinstance(self.data, list):
            data = [item.to_dict() for item in self.data]
        else:
            data = self.data.to_dict() if self.data is not None else None
        return {"ok": self.ok, "data": data, "errors": [e.to_dict() for e in self.errors]}


def _clean(value: str) -> str:
    return unicodedata.normalize("NFC", value.strip())


def _key(value: str) -> str:
    return " ".join(_clean(value).casefold().split())


def _boolean(value: str | bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        key = value.strip().casefold()
        if key in {"true", "yes", "1"}:
            return True
        if key in {"false", "no", "0", ""}:
            return False
    raise ValueError("Expected yes/no, true/false or 1/0.")


def _decode(raw: str | bytes) -> str:
    if isinstance(raw, str):
        if len(raw.encode("utf-8")) > MAX_BYTES:
            raise OverflowError("File exceeds 1 MB (1,000,000 bytes).")
        return raw.removeprefix("\ufeff")
    if not isinstance(raw, bytes):
        raise TypeError("Expected UTF-8 text or bytes.")
    if len(raw) > MAX_BYTES:
        raise OverflowError("File exceeds 1 MB (1,000,000 bytes).")
    return raw.decode("utf-8-sig")


def _issue(errors, row, column, code, message):
    errors.append(ValidationIssue(row, column, code, message))


def validate_guest_csv(raw: str | bytes) -> ValidationResult[list[Guest]]:
    """Validate complete CSV, returning guests only when every validation passes.

    CSV row numbers are physical 1-based start lines (header is line 1).
    Keep-apart references use guest names separated by semicolons and are
    resolved into stable guest IDs, symmetrically. Duplicate names are rejected
    rather than silently selecting one person.
    """
    errors: list[ValidationIssue] = []
    try:
        text = _decode(raw)
    except OverflowError as exc:
        return ValidationResult(errors=[ValidationIssue(None, "file", "file_too_large", str(exc))])
    except (UnicodeError, TypeError) as exc:
        return ValidationResult(errors=[ValidationIssue(None, "file", "invalid_encoding", str(exc))])
    if not text.strip():
        return ValidationResult(errors=[ValidationIssue(None, "file", "empty_file", "Guest CSV is empty.")])
    if "\x00" in text:
        return ValidationResult(errors=[ValidationIssue(None, "file", "invalid_csv", "CSV contains a NUL character.")])

    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        header = next(reader)
    except (StopIteration, csv.Error):
        return ValidationResult(errors=[ValidationIssue(1, "header", "invalid_csv", "Cannot read CSV header.")])
    columns = [_clean(col).casefold() for col in header]
    if len(set(columns)) != len(columns):
        _issue(errors, 1, "header", "duplicate_column", "Duplicate column names are not allowed.")
    for col in sorted(REQUIRED_GUEST_COLUMNS - set(columns)):
        _issue(errors, 1, col, "missing_column", f"Required column '{col}' is missing.")
    for col in sorted(set(columns) - REQUIRED_GUEST_COLUMNS - OPTIONAL_GUEST_COLUMNS):
        _issue(errors, 1, col, "unknown_column", f"Unknown column '{col}'.")
    if errors:
        return ValidationResult(errors=errors)

    guests: list[Guest] = []
    pending: list[tuple[Guest, int, list[str]]] = []
    names: dict[str, list[tuple[Guest, int]]] = defaultdict(list)
    ids: dict[str, int] = {}
    count = 0
    try:
        while True:
            row_num = reader.line_num + 1
            try:
                row = next(reader)
            except StopIteration:
                break
            if not row or (len(row) == 1 and not row[0].strip()):
                continue
            count += 1
            if count > MAX_GUESTS:
                _issue(errors, row_num, "file", "too_many_rows", f"Maximum {MAX_GUESTS} guest rows.")
                break
            if len(row) != len(columns):
                _issue(errors, row_num, "row", "wrong_column_count", "Row must contain the same number of fields as the header.")
                continue
            values = {col: _clean(val) for col, val in zip(columns, row)}
            name = values["name"]
            guest_id = values.get("guest_id") or f"G{count:04d}"
            if not name:
                _issue(errors, row_num, "name", "required", "Guest name cannot be empty.")
            if _key(guest_id) in ids:
                _issue(errors, row_num, "guest_id", "duplicate_id", f"Guest ID already used at row {ids[_key(guest_id)]}.")
            else:
                ids[_key(guest_id)] = row_num
            flags = {}
            for field_name in ("elderly", "wheelchair"):
                try:
                    flags[field_name] = _boolean(values[field_name])
                except ValueError as exc:
                    flags[field_name] = False
                    _issue(errors, row_num, field_name, "invalid_boolean", str(exc))
            guest = Guest(guest_id, name, values["group"], flags["elderly"], flags["wheelchair"],
                          preferred_location=values.get("preferred_location", ""))
            guests.append(guest)
            if name:
                names[_key(name)].append((guest, row_num))
            refs = [_clean(ref) for ref in values["keep_apart"].split(";") if _clean(ref)]
            pending.append((guest, row_num, refs))
    except csv.Error as exc:
        _issue(errors, max(2, reader.line_num), "row", "invalid_csv", f"Malformed CSV: {exc}")

    if count == 0:
        _issue(errors, None, "file", "no_guests", "CSV has a header but no guests.")
    for matches in names.values():
        if len(matches) > 1:
            rows = ", ".join(str(num) for _, num in matches)
            for guest, row_num in matches:
                _issue(errors, row_num, "name", "duplicate_name",
                       f"Name '{guest.name}' is duplicated at rows {rows}. Use unique guest display names.")

    # Resolve references after collecting the complete list. Symmetric edges keep
    # the later solver independent of which guest declared the restriction.
    for guest, row_num, refs in pending:
        for ref in refs:
            matches = names.get(_key(ref), [])
            if not matches:
                _issue(errors, row_num, "keep_apart", "unknown_guest", f"Unknown guest '{ref}'.")
            elif len(matches) > 1:
                _issue(errors, row_num, "keep_apart", "ambiguous_guest", f"Several guests match '{ref}'.")
            elif matches[0][0] is guest:
                _issue(errors, row_num, "keep_apart", "self_reference", "A guest cannot be kept apart from themselves.")
            else:
                other = matches[0][0]
                if other.guest_id not in guest.keep_apart:
                    guest.keep_apart.append(other.guest_id)
                if guest.guest_id not in other.keep_apart:
                    other.keep_apart.append(guest.guest_id)
    return ValidationResult(data=None if errors else guests, errors=errors)


def validate_tables(raw: str | bytes | list[dict]) -> ValidationResult[list[Table]]:
    """Validate a table layout: a JSON array, or a Python list of table objects."""
    errors: list[ValidationIssue] = []
    if isinstance(raw, (str, bytes)):
        try:
            raw = json.loads(_decode(raw))
        except (ValueError, TypeError, OverflowError) as exc:
            return ValidationResult(errors=[ValidationIssue(None, "tables", "invalid_json", str(exc))])
    if not isinstance(raw, list) or not raw:
        return ValidationResult(errors=[ValidationIssue(None, "tables", "empty_tables", "Expected a non-empty array of tables.")])
    if len(raw) > MAX_GUESTS:
        return ValidationResult(errors=[ValidationIssue(None, "tables", "too_many_tables", "Maximum 2,000 tables.")])
    tables: list[Table] = []
    ids = set()
    for row_num, item in enumerate(raw, 1):
        if not isinstance(item, dict):
            _issue(errors, row_num, "table", "invalid_table", "Table must be an object.")
            continue
        for key in sorted(TABLE_REQUIRED - item.keys()):
            _issue(errors, row_num, key, "missing_column", f"Required field '{key}' is missing.")
        for key in sorted(item.keys() - TABLE_REQUIRED - TABLE_OPTIONAL, key=str):
            _issue(errors, row_num, str(key), "unknown_column", f"Unknown field '{key}'.")
        name = item.get("name")
        table_id = item.get("table_id", f"T{row_num:03d}")
        location = item.get("location", "")
        for field_name, value in (("name", name), ("table_id", table_id), ("location", location)):
            if not isinstance(value, str) or (field_name != "location" and not value.strip()):
                _issue(errors, row_num, field_name, "invalid_text", "Expected a text value." )
        if not isinstance(table_id, str):
            table_id = f"T{row_num:03d}"
        table_id = _clean(table_id)
        if _key(table_id) in ids:
            _issue(errors, row_num, "table_id", "duplicate_id", "Table ID already exists.")
        ids.add(_key(table_id))
        capacity = item.get("capacity")
        if isinstance(capacity, bool) or not isinstance(capacity, int) or not 1 <= capacity <= MAX_GUESTS:
            _issue(errors, row_num, "capacity", "invalid_capacity", "Capacity must be an integer from 1 to 2,000.")
            capacity = 1
        flags = {}
        for field_name in ("warm", "accessible"):
            try:
                flags[field_name] = _boolean(item.get(field_name))
            except ValueError as exc:
                flags[field_name] = False
                _issue(errors, row_num, field_name, "invalid_boolean", str(exc))
        tables.append(Table(table_id, _clean(name) if isinstance(name, str) else "", capacity,
                            flags["warm"], flags["accessible"], _clean(location) if isinstance(location, str) else ""))
    return ValidationResult(data=None if errors else tables, errors=errors)


def validate_event(event_id: str, name: str, guest_csv: str | bytes, tables: str | bytes | list[dict]) -> ValidationResult[Event]:
    """Validate both inputs and simple capacity/accessibility checks before persistence.

    This does not guarantee a feasible seating plan: keep-apart and other
    interactions must be solved by the optimizer.
    """
    guests_result = validate_guest_csv(guest_csv)
    tables_result = validate_tables(tables)
    errors = guests_result.errors + tables_result.errors
    for key, value in (("event_id", event_id), ("name", name)):
        if not isinstance(value, str) or not value.strip():
            _issue(errors, None, key, "required", f"Event {key} is required.")
    if errors:
        return ValidationResult(errors=errors)
    guests = guests_result.data
    valid_tables = tables_result.data
    if sum(t.capacity for t in valid_tables) < len(guests):
        _issue(errors, None, "capacity", "insufficient_capacity", "Total available seats are fewer than guests.")
    if sum(t.capacity for t in valid_tables if t.accessible) < sum(g.wheelchair for g in guests):
        _issue(errors, None, "accessible", "insufficient_accessible_seats", "Not enough accessible seating for wheelchair users.")
    return ValidationResult(data=None if errors else Event(_clean(event_id), _clean(name), guests, valid_tables), errors=errors)
