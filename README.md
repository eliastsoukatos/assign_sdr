# Overview

This project is a simple Flask API that assigns incoming leads to SDRs using an SQLite database (`app.db`) instead of a CSV file.

It exposes one endpoint:

- `POST /assign-lead`

Expected request body:

```json
{
  "lead_email": "example@company.com",
  "score": 85
}
```

Assignment rules:

- Default: assign to the SDR with the **lowest `current_load`**.
- Tie-breaker: alphabetical `sdr_email`.
- If `score > 80`: prioritize SDRs where `is_high_performer = 1` (still lowest load first, then alphabetical).
- After assignment, the selected SDR's `current_load` is incremented by 1.

The database is auto-created and seeded on first run with 6 fake SDR records (2 marked as high performers).

---

# Setup

## 1) Create and activate a virtual environment (recommended)

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

## 2) Install dependencies

```bash
pip install -r requirements.txt
```

---

# Run

Start the API locally:

```bash
python app.py
```

The app runs on:

- `http://127.0.0.1:5000`

On first startup, `app.db` is created automatically (if missing), schema is created, and seed data is inserted.

---

# Test Endpoint

## cURL example

```bash
curl -X POST http://127.0.0.1:5000/assign-lead \
  -H "Content-Type: application/json" \
  -d '{"lead_email":"example@company.com","score":85}'
```

Example success response:

```json
{
  "assigned_sdr_email": "sdr1@cube.com",
  "new_load": 4
}
```

## Postman

1. Method: `POST`
2. URL: `http://127.0.0.1:5000/assign-lead`
3. Headers: `Content-Type: application/json`
4. Body (raw JSON):

```json
{
  "lead_email": "example@company.com",
  "score": 75
}
```

## Validation examples

- Missing fields returns `400`
- Non-integer score returns `400`
- Score outside `0-100` returns `400`

---

# Troubleshooting

## `ModuleNotFoundError: No module named 'flask'`

Install dependencies again:

```bash
pip install -r requirements.txt
```

## Port already in use

Stop the conflicting process or run with another port by editing `app.py`:

```python
app.run(host="0.0.0.0", port=5001, debug=True)
```

## Reset database state

If you want to reset seeded loads, stop the app and remove the DB file:

```bash
rm app.db
```

Then run:

```bash
python app.py
```

---

## Simple Deploy (Heroku/Render style)

This is a basic Flask app and can be deployed easily.

General steps:

1. Push this repo to GitHub.
2. Create a new Web Service in Render (or app in Heroku-like platform).
3. Build command:

```bash
pip install -r requirements.txt
```

4. Start command:

```bash
python app.py
```

Notes:

- This project uses SQLite (`app.db`) for simplicity.
- On platforms with ephemeral filesystems, database changes may not persist across restarts unless a persistent disk is configured.