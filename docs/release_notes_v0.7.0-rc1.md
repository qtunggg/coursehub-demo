# CourseHub v0.7.0-rc1

## New
- Optional filtering for `GET /sections`: `available_only` (boolean) and `course_code`
  (trimmed, case-insensitive). No parameter → same list and order as before.
- React checkbox "Chỉ hiện lớp còn chỗ" now sends `available_only=true` to the API instead of filtering
  in the browser.
- `scripts/smoke_release.py`: read-only smoke test through Nginx.
- Optional `DEMO_READ_ONLY=1` middleware (default off) returns 403 for every non GET/HEAD/OPTIONS request.

## Verified
- Backend `pytest backend/tests -q`: **20 passed** (3 OpenAPI contract + 6 filter unit + 7 HTTP route + 4 demo guard).
- Frontend `npm test`: **8/8 pass**; `npm run build`: **PASS**.
- Docker Compose (`docker compose up --build`) + `python scripts/smoke_release.py`: **PASS**
  (backend healthy, `available_only=true` returned 3 sections, all `remaining > 0`).
- Regression on host PostgreSQL: POST unknown student **404**, duplicate **409**, full section **409**,
  DELETE missing enrollment **404**, unknown student enrollments **404**; enrollment count unchanged (5).
- 201/204: **not run on this machine** – the local `coursehub` database does not have the
  `enrollment_events` table (Week 5 migration 001 not applied there). See Known issues.
- CI (Backend / Frontend / Docker): see the GitHub Actions run of the release commit.

## Known issues / Limitations
- Local DB on the dev machine is missing `database/migrations/001_add_enrollment_events.sql`; successful
  POST/DELETE would hit 500 there until the migration is applied (not done in Week 7 – no schema change).
- `course_code` filtering is application-side; PostgreSQL still returns every row of the view.
- PostgreSQL for the classroom demo stays on the host in local mode; CI does not run a database.
- No authentication/authorization: do not publish real data. Any free deployment must be an isolated,
  read-only demo with fake data (`DEMO_READ_ONLY=1`).

## Run
```
python -m pytest backend/tests -q
cd frontend && npm ci && npm test && npm run build && cd ..
docker compose up --build          # http://127.0.0.1:8080
python scripts/smoke_release.py    # --base-url http://127.0.0.1:8081 if ports changed
```
