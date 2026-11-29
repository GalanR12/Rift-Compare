# Rift Compare

Rift Compare compares two League of Legends players using their recent ranked
match history. Users can select Ranked Solo/Duo or Ranked Flex. It reports
role-aware aggregates, champion pools, and shared same-team games without
combining unlike roles or producing an arbitrary overall "skill score."

The Team Impact tab loads one player's recent games and ranks all five players
on their team from `MVP` to `TROLL XD` using a role-weighted Impact Score.
Champion Pool rows and Team Impact players include champion icons.

## Local setup

Prerequisites:

- Node.js 20 or newer and npm
- Python 3.12 or newer

Create a root `.env` from `.env.example` and set `RIOT_API_KEY`. The key is read
only by Django.

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

### Frontend

```powershell
cd frontend
npm ci
npm run dev
```

Vite proxies `/api` to Django at `http://127.0.0.1:8000`.

The main API endpoints are:

```text
POST /api/comparisons/
POST /api/team-impact/
GET  /api/health/
```

## Local Docker

Docker runs the production-style frontend build through Nginx and the Django
application through Gunicorn. The SQLite database is stored in the
`backend_data` Docker volume.

```powershell
if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }
notepad '.env'
# Set RIOT_API_KEY if it is empty, then:
docker compose config
docker compose build
docker compose up -d
.\scripts\docker-smoke-test.ps1
```

Open:

```text
http://127.0.0.1:8080
```

Useful checks:

```powershell
docker compose ps
docker compose logs --tail=100 backend frontend
curl.exe http://127.0.0.1:8080/api/health/
```

To include a live comparison in the smoke test, provide both Riot IDs through
environment variables without placing them in a file:

```powershell
$env:SMOKE_PLAYER_1_GAME_NAME = "ExampleOne"
$env:SMOKE_PLAYER_1_TAG_LINE = "EUW"
$env:SMOKE_PLAYER_1_PLATFORM = "euw1"
$env:SMOKE_PLAYER_2_GAME_NAME = "ExampleTwo"
$env:SMOKE_PLAYER_2_TAG_LINE = "EUW"
$env:SMOKE_PLAYER_2_PLATFORM = "euw1"
$env:SMOKE_QUEUE_ID = "420"
.\scripts\docker-smoke-test.ps1
```

The script verifies the frontend, backend health, two player profiles, and the
presence of the `sharedMatches` response field. It never prints the Riot API
key.

To include the Team Impact endpoint in the smoke test, provide one Riot ID:

```powershell
$env:SMOKE_IMPACT_GAME_NAME = "ExampleOne"
$env:SMOKE_IMPACT_TAG_LINE = "EUW"
$env:SMOKE_IMPACT_PLATFORM = "euw1"
$env:SMOKE_QUEUE_ID = "440"
.\scripts\docker-smoke-test.ps1
```

The Team Impact check verifies the selected player, five-player team rankings,
and the allowed labels `MVP`, `2nd`, `3rd`, `4th`, and `TROLL XD`.

Stop the stack without deleting the database:

```powershell
docker compose down
```

## Verification

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe manage.py check

cd ..\frontend
npm run test -- --run
npm run lint
npm run build
npx playwright test
```

All automated Riot API tests use local fake clients or recorded fixture-shaped
payloads. They never require a real Riot key.

## Product rules

- `teamPosition` is authoritative; `individualPosition` is used only as a
  fallback.
- ADC and Support are distinct roles even though both play in the bottom lane.
- Same-role aggregate comparison requires at least three matches for each
  player. Three to nine matches produces a low-sample warning.
- Shared matches are games where both players were on the same team.
- Co-op impact ratings use role-weighting and are not official Riot ratings.
- Champion pick share is calculated against the player's eligible matches for
  the selected queue and sample.
- Team Impact is a per-match, role-weighted 0-100 score; it is not a universal
  player rating.
- Riot Match-V5 does not expose post-game letter grades such as S+/A-.
- `TROLL XD` is the playful label for the lowest Team Impact score.
