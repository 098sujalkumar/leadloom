from __future__ import annotations

import json
import re
from typing import Any

SERVICE_MARKETS = {
    ("austin", "tx"): {"country": "US", "label": "Austin, TX", "typical_max": 1_200_000},
    ("toronto", "on"): {"country": "CA", "label": "Toronto, ON", "typical_max": 1_800_000},
    ("mississauga", "on"): {"country": "CA", "label": "Mississauga, ON", "typical_max": 1_400_000},
    ("dallas", "tx"): {"country": "US", "label": "Dallas, TX", "typical_max": 900_000},
    ("vancouver", "bc"): {"country": "CA", "label": "Vancouver, BC", "typical_max": 2_200_000},
}

HOT_KEYWORDS = (
    "pre-approved",
    "preapproved",
    "cash",
    "ready to buy",
    "this week",
    "asap",
    "relocating",
    "sold my",
    "offer",
    "tour",
    "showing",
)
COLD_KEYWORDS = (
    "just looking",
    "maybe next year",
    "curious",
    "browsing",
    "not sure",
    "someday",
)


def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


def analyze_lead(payload: dict[str, Any]) -> dict[str, Any]:
    city = _norm(payload.get("city", ""))
    region = _norm(payload.get("region", ""))
    message = (payload.get("message") or "").lower()
    source = (payload.get("source") or "website").lower()
    timeline = (payload.get("timeline") or "").lower()
    interest = (payload.get("property_interest") or "").lower()
    preapproved = bool(payload.get("preapproved"))
    budget_max = int(payload.get("budget_max") or 0)
    phone = payload.get("phone") or ""
    email = payload.get("email") or ""

    score = 38
    reasons: list[str] = []

    market = SERVICE_MARKETS.get((city, region))
    if market:
        score += 12
        reasons.append(f"In-market: {market['label']} is a Northline coverage city.")
        if budget_max and budget_max >= int(market["typical_max"] * 0.45):
            score += 8
            reasons.append("Budget is in a realistic band for this market.")
        elif budget_max and budget_max < 250_000:
            score -= 12
            reasons.append("Stated budget is below typical inventory in this market.")
    else:
        score -= 8
        reasons.append("Location is outside core Austin/GTA coverage — lower conversion odds.")

    timeline_map = {
        "immediate": 26,
        "1-3 months": 18,
        "3-6 months": 8,
        "6+ months": -6,
    }
    if timeline in timeline_map:
        score += timeline_map[timeline]
        reasons.append(f"Timeline signal: {timeline}.")

    if preapproved:
        score += 18
        reasons.append("Mortgage pre-approval present — finance risk is lower.")
    else:
        reasons.append("No pre-approval on file — agent should qualify financing early.")

    if any(k in message for k in HOT_KEYWORDS):
        score += 14
        reasons.append("Message language shows high purchase intent.")
    if any(k in message for k in COLD_KEYWORDS):
        score -= 12
        reasons.append("Message language is exploratory rather than transactional.")

    source_map = {
        "referral": 16,
        "website": 6,
        "zillow": 8,
        "realtor.ca": 8,
        "realtor.com": 8,
        "instagram": 2,
        "facebook": 1,
    }
    if source in source_map:
        score += source_map[source]
        reasons.append(f"Lead source quality: {source}.")

    if interest in {"house", "detached", "investment"}:
        score += 4
    if phone and email:
        score += 6
        reasons.append("Complete contact path (phone + email).")
    elif not phone:
        score -= 4
        reasons.append("Missing phone — slower to convert.")

    score = max(8, min(99, score))
    temperature = "hot" if score >= 70 else "cold"

    first = payload.get("first_name") or "this buyer"
    city_label = payload.get("city") or "the area"
    if temperature == "hot":
        summary = (
            f"{first} looks like an active buyer in {city_label}. "
            "Route to CRM immediately, send a same-day intro, and lock a showing or buyer consult."
        )
        status = "routed_crm"
    else:
        summary = (
            f"{first} is not ready to transact yet. "
            "Keep them out of the agent’s live pipeline and enroll in a 14-day nurture sequence."
        )
        status = "nurture"

    return {
        "score": score,
        "temperature": temperature,
        "status": status,
        "ai_summary": summary,
        "ai_reasons": json.dumps(reasons),
        "reasons": reasons,
    }
