# Rift Compare

Rift Compare compares two League of Legends players using their recent ranked
match history. Users can select Ranked Solo/Duo or Ranked Flex. It reports
role-aware aggregates, champion pools, and direct head-to-head games without
combining unlike roles or producing an arbitrary overall "skill score."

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
- Direct head-to-head matches are shown separately and never treated as an
  aggregate result.
- Champion pick share is calculated against the player's eligible matches for
  the selected queue and sample.
