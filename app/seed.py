from app.database import SessionLocal
from app.pipeline import ingest_lead

SEED_PAYLOADS = [
    {
        "first_name": "Marcus",
        "last_name": "Hale",
        "email": "marcus.hale@example.com",
        "phone": "+1 512 555 0199",
        "city": "Austin",
        "region": "TX",
        "country": "US",
        "budget_min": 750000,
        "budget_max": 980000,
        "timeline": "immediate",
        "preapproved": True,
        "property_interest": "house",
        "source": "referral",
        "message": "Sold my condo last week. Pre-approved. Need a showing this week near Mueller.",
    },
    {
        "first_name": "Priya",
        "last_name": "Shah",
        "email": "priya.shah@example.com",
        "phone": "+1 416 555 0172",
        "city": "Toronto",
        "region": "ON",
        "country": "CA",
        "budget_min": 1100000,
        "budget_max": 1450000,
        "timeline": "1-3 months",
        "preapproved": True,
        "property_interest": "condo",
        "source": "realtor.ca",
        "message": "Relocating from Calgary. Ready to buy a 2-bed downtown. Can tour this month.",
    },
    {
        "first_name": "Dylan",
        "last_name": "Ortiz",
        "email": "dylan.ortiz@example.com",
        "phone": "",
        "city": "Austin",
        "region": "TX",
        "country": "US",
        "budget_min": 300000,
        "budget_max": 350000,
        "timeline": "6+ months",
        "preapproved": False,
        "property_interest": "condo",
        "source": "instagram",
        "message": "Just looking for now, maybe next year. Curious what prices are doing.",
    },
    {
        "first_name": "Elena",
        "last_name": "Brooks",
        "email": "elena.brooks@example.com",
        "phone": "+1 647 555 0133",
        "city": "Mississauga",
        "region": "ON",
        "country": "CA",
        "budget_min": 850000,
        "budget_max": 950000,
        "timeline": "3-6 months",
        "preapproved": False,
        "property_interest": "house",
        "source": "website",
        "message": "First home. Not sure about neighbourhoods yet. Would like a market snapshot.",
    },
    {
        "first_name": "James",
        "last_name": "Whitfield",
        "email": "j.whitfield@example.com",
        "phone": "+1 214 555 0104",
        "city": "Dallas",
        "region": "TX",
        "country": "US",
        "budget_min": 1200000,
        "budget_max": 1600000,
        "timeline": "immediate",
        "preapproved": True,
        "property_interest": "investment",
        "source": "zillow",
        "message": "Cash + financing mix. Looking at a small portfolio. Can fly in for tours ASAP.",
    },
]


def seed_if_empty() -> None:
    db = SessionLocal()
    try:
        from app.database import Lead

        if db.query(Lead).count() > 0:
            return
        for payload in SEED_PAYLOADS:
            ingest_lead(db, payload)
    finally:
        db.close()
