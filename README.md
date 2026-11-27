# Leadloom — Northline Realty demo

AI lead management for US/Canada real-estate teams.

**Offer:** We help real-estate companies respond to, qualify, and follow up with leads automatically.

This repo is a **client-looking demo**, not a platform. Fake brokerage: **Northline Realty** (Austin + Toronto). Fake data on first launch.

```
Website lead → webhook → AI score → Hot (CRM → email → calendar → appointment)
                                 → Cold (nurture → follow-up)
```

## Run

```bash
cd ~/Projects/leadloom
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Open:

- Public site (lead form): http://127.0.0.1:8000/
- Northline command center: http://127.0.0.1:8000/ops
- Webhook: `POST http://127.0.0.1:8000/webhooks/lead`

## Demo a Zillow-style payload

```bash
curl -X POST http://127.0.0.1:8000/webhooks/lead \
  -H 'Content-Type: application/json' \
  -d '{
    "first_name": "Ava",
    "last_name": "Nguyen",
    "email": "ava.nguyen@example.com",
    "phone": "+1 512 555 0188",
    "city": "Austin",
    "region": "TX",
    "country": "US",
    "budget_min": 890000,
    "budget_max": 1100000,
    "timeline": "immediate",
    "preapproved": true,
    "property_interest": "house",
    "source": "zillow",
    "message": "Pre-approved. Ready to buy. Want a tour this week in East Austin."
  }'
```

Scoring is a deterministic intent engine (no API key). Swap in an LLM later without changing the pipeline.
