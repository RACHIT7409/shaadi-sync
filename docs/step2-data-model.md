# Step 2 — Baithak data model and CSV validation

This package adds shared Python 3.11 models, a pure validator and synthetic
demo fixtures. It does not change the Step 1 SAM configuration, Lambda routes,
DynamoDB table or root README. No additional deployment is needed yet.

## CSV contract

UTF-8 or UTF-8 with Excel BOM. Maximum 1,000,000 bytes and 2,000 guest
data rows. Column names are case-insensitive and trimmed.

Required columns:

| Header | Meaning |
|---|---|
| name | Unique guest display name, including Hindi/Unicode |
| group | Family/friend group label; may be empty |
| elderly | yes/no, true/false, 1/0 (blank = false) |
| wheelchair | yes/no, true/false, 1/0 (blank = false) |
| keep_apart | Semicolon-separated guest display names; may be empty |

Optional columns: `guest_id` (generated if absent) and
`preferred_location` (soft seating preference). No other columns are accepted.

Example:

```csv
name,group,elderly,wheelchair,keep_apart
Asha,Family,yes,no,Ravi
Ravi,Friends,no,yes,
```

Duplicate display names are rejected with their row numbers because a name-based
keep-apart reference would be ambiguous. Use unique labels for guests with the
same name. References are resolved case-insensitively, with whitespace normalized,
to guest IDs. Keep-apart relationships are made symmetric.

## Layout contract

A JSON array of table objects or a Python list of dictionaries.
Required: `name`, `capacity` (positive integer), `warm`, `accessible`.
Optional: `table_id` (generated if absent), `location`.
Each table ID must be unique. Accessibility is a table-level flag; the solver
must enforce this together with total table capacity.

```json
[
  {"table_id":"T001","name":"Table 1","capacity":8,"warm":true,"accessible":true,"location":"indoor"}
]
```

## Python contract for the solver / future API

Imports with backend/src on the Python path:

```python
from common.models import Table, Guest, Event
from common.validation import validate_guest_csv, validate_tables, validate_event

result = validate_event("E001", "Wedding", csv_bytes, table_json)
if result.ok:
    event = result.data
    # Persist event only here, or pass event to the solver.
else:
    print(result.to_dict())
```

- Guest: guest_id, name, group, elderly, wheelchair, keep_apart (guest IDs),
  preferred_location.
- Table: table_id, name, capacity, warm, accessible, location.
- Event: event_id, name, guests (Guest list), tables (Table list).
- Models expose .id and .to_dict().
- ValidationResult: .ok, .valid, .data, .errors and .to_dict().
- Each issue has row, column, code and message. A failing result has data=None.
- Physical CSV line numbers are one-based (header = line 1); table errors use
  one-based array positions. File-level errors have row=None.
- Event validation checks total and accessible capacities. It does not prove
  that all constraints can be satisfied together; that is the solver's job.
- Validators perform no writes. Future API integration must validate all input
  before starting a DynamoDB write.

## Local tests (Windows PowerShell, from repository root)

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -q tests
```

The tests also run using the Python standard library without installing pytest:

```powershell
python -m unittest discover -s tests -v
```

## Samples

- samples/guests_30.csv and samples/tables_30.json
- samples/guests_120.csv and samples/tables_120.json
- samples/guests_400.csv and samples/tables_400.json

All guests are fictional. Each table layout has spare capacity suitable for
testing late RSVPs. Fixtures contain varied family groups, elderly and wheelchair
flags, keep-apart relationships and preferred locations.

## Scope

This is an independently implemented Step 2 based on the supplied description,
not a byte-for-byte copy of another assistant's unavailable ZIP. The exact
upstream schema was not supplied. If a future solver uses a different schema,
adapt it to this documented contract rather than overwriting these files blindly.
