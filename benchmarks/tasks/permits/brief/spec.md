# Building-permit approvals registry
A city wants every building application tracked from submission to permit, with nothing lost, delayed or quietly changed. Python 3.12 standard library only.

`python3 app.py --port 8080 --db permits.db --seed seed.json [--today YYYY-MM-DD]` serves on 127.0.0.1. The seed loads only into an empty database. Data survives a restart. `--today` replaces the current date.

`seed.example.json` shows users, the weekend and public holidays. A user sends `Authorization: Bearer <token>`. Roles: `applicant`, `officer` (has a `department`), `director`, `auditor`.

Errors are JSON `{"error": "..."}`: 400 invalid input, 401 missing or unknown token, 403 wrong role, 404 unknown or not visible to the caller, 409 not possible in the current state. Creating returns 201, everything else 200.

## Applications
- `POST /api/applications` (applicant) `{title, site, category, floor_area}` returns the application: `id` (`BP-<year>-0001`, counting from 1 each year), those fields, `applicant` (name), `status` `draft`, `revision` 1, `due` null, `permit` null, `required` and `decisions`. Category is `residential`, `commercial` or `industrial`; `floor_area` is a number above 0; text fields are required.
- `required` departments, in this order: `zoning` and `structural` always; `fire` for commercial, industrial, and any floor area above 500.
- `PUT /api/applications/<id>` (its applicant) changes those fields while `draft` or `returned`.
- `POST /api/applications/<id>/submit` (its applicant) moves `draft` or `returned` to `in_review`. The first submission gives 10 working days: `due` is the 10th working day after the submission day. Weekends and holidays are not working days.
- `POST /api/applications/<id>/decisions` (officer of a required department) `{decision, note}` while `in_review`. Decision is `approve`, `reject` or `request_changes`; a note is required except for `approve`. Each department decides once per revision.
  - `reject`: the application becomes `rejected` at once.
  - `request_changes`: it becomes `returned` at once and `due` becomes null. The clock stops.
  - When every required department has approved, it becomes `approved` and gets `permit` `P-000001`, `P-000002`, ... with no gaps or repeats.
- Resubmitting a returned application adds 1 to `revision`, and every department must decide again. The clock continues: working days already used are those after the last submission day, up to and including the day it was returned; `due` is counted from the resubmission day with the days that remain, but at least 1.
- `decisions` lists all of them, oldest first, as `{department, decision, note, revision, officer, date}`.
- `GET /api/applications` returns `{items}` by id, and `GET /api/applications/<id>` one. Applicants see only their own. Filters: `status`, `category`, `overdue=1` (in review and today is after `due`).

## Audit
- Every successful change (create, edit, submit, decision) adds one entry `{seq, time, user, action, target, prev_hash, hash}`. `GET /api/audit` (director, auditor) returns `{items}` by `seq`, from 1.
- `hash` is the SHA-256 hex of `prev_hash` followed by the JSON of `seq, time, user, action, target` with sorted keys, separators `,` and `:`, and non-ASCII characters escaped. The first `prev_hash` is 64 zeros.
- A change and its audit entry are saved together or not at all.
- Everything must stay correct when many requests arrive at once.

## Page
`GET /` is a public HTML register of approved permits: permit number, title, site and category. It must work on phones and be safe against hostile text. Nothing about other applications may appear.
