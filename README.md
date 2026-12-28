# ColdMail

Self-hosted cold email outreach with inbox rotation, a warmup ramp, reply detection, and a send scheduler that refuses to fire at 3am.

I built this because hosted outreach tools charge per seat, hold your sending credentials, and treat deliverability like magic. Here the database is SQLite, the credentials are encrypted with Fernet, and you can read every line of the send loop.

## What it actually does

`coldmail/backend/app/main_cli.py` is the Typer CLI. `coldmail/backend/app/services/` holds the scheduler, warmup engine, and IMAP reply detector. `coldmail/frontend` is a Vite + React dashboard on port 5173 talking to the FastAPI backend on 8000.

- Multiple sending accounts, each with its own SMTP and optional IMAP config, rotated across sends.
- Warmup ramps daily volume from `WARMUP_START_LIMIT` by `WARMUP_INCREMENT` every `WARMUP_INCREMENT_DAYS`, instead of blasting a fresh domain on day one.
- Send window (`SEND_WINDOW_START` to `SEND_WINDOW_END`), weekdays-only mode, and randomized delays between `MIN_DELAY_SECONDS` and `MAX_DELAY_SECONDS`.
- IMAP reply detection stops a sequence the moment a prospect answers. Nothing is worse than a fourth follow-up after a "not interested".
- Open and click tracking through `TRACKING_DOMAIN`, plus bounce handling.
- SMTP passwords are encrypted at rest with `ENCRYPTION_KEY` generated during `coldmail init`.

## Start it

```bash
cd coldmail/backend
python3 -m venv venv && . venv/bin/activate
pip install -r requirements.txt
coldmail init
uvicorn app.main:app --reload
```

In a second shell:

```bash
cd coldmail/frontend
npm install
npm run dev
```

API docs at `http://localhost:8000/docs`, dashboard at `http://localhost:3000` or whatever Vite prints.

## CLI

```bash
coldmail account add --email you@domain.com --smtp smtp.domain.com --password "app-password" --imap imap.domain.com --limit 40 --warmup
coldmail account list
coldmail account test --email you@domain.com
coldmail campaign create --name "agency founders"
coldmail contact import 1 leads.csv --email-col email --name-col first_name
coldmail sequence add ...
coldmail campaign start 1
coldmail campaign pause 1
coldmail campaign stats 1
coldmail run
```

`coldmail run` is the daemon that drains the send queue and polls IMAP for replies. Everything else just writes state to SQLite.

## Config

All settings come from `coldmail/backend/.env.example`: `ENCRYPTION_KEY`, `SECRET_KEY`, `DATABASE_URL`, `DEFAULT_DAILY_LIMIT`, `WARMUP_START_LIMIT`, `WARMUP_INCREMENT`, `WARMUP_INCREMENT_DAYS`, `SEND_WINDOW_START`, `SEND_WINDOW_END`, `MIN_DELAY_SECONDS`, `MAX_DELAY_SECONDS`, `WEEKDAYS_ONLY`, `TRACKING_DOMAIN`, `DEBUG`.

## Honest limits

Deliverability is still your problem. SPF, DKIM, DMARC, domain age, and complaint rates decide whether your mail lands, and no scheduler in the world fixes a burnt domain. Keep daily volume boring and use real app passwords.

The backend uses `aiosqlite`, which is right for one operator and wrong for a multi-user hosted service. `coldmail.db` and `.env` are gitignored, and the sample CSV in `backend/` is dummy data, not a real lead list. There are no automated tests yet, so check the CLI against a throwaway account before pointing it at a client domain.
