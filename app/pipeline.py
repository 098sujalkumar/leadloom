from __future__ import annotations

from datetime import timedelta

from sqlalchemy.orm import Session

from app.database import Activity, Appointment, EmailLog, Lead, utcnow
from app.scoring import analyze_lead

AGENT = "Sarah Chen"
FROM_EMAIL = "sarah.chen@northlinerealty.com"


def add_activity(db: Session, lead_id: int, kind: str, title: str, detail: str, channel: str = "system") -> None:
    db.add(
        Activity(
            lead_id=lead_id,
            kind=kind,
            title=title,
            detail=detail,
            channel=channel,
        )
    )


def ingest_lead(db: Session, payload: dict) -> Lead:
    analysis = analyze_lead(payload)
    lead = Lead(
        first_name=payload.get("first_name") or "Unknown",
        last_name=payload.get("last_name") or "",
        email=payload.get("email") or "",
        phone=payload.get("phone") or "",
        city=payload.get("city") or "",
        region=payload.get("region") or "",
        country=payload.get("country") or ("CA" if payload.get("region") in {"ON", "BC"} else "US"),
        budget_min=int(payload.get("budget_min") or 0),
        budget_max=int(payload.get("budget_max") or 0),
        timeline=payload.get("timeline") or "3-6 months",
        preapproved=bool(payload.get("preapproved")),
        property_interest=payload.get("property_interest") or "house",
        source=payload.get("source") or "website",
        message=payload.get("message") or "",
        score=analysis["score"],
        temperature=analysis["temperature"],
        status=analysis["status"],
        ai_summary=analysis["ai_summary"],
        ai_reasons=analysis["ai_reasons"],
        assigned_agent=AGENT,
    )
    db.add(lead)
    db.flush()

    add_activity(
        db,
        lead.id,
        "webhook",
        "Website lead received",
        f"Inbound webhook from {lead.source}. Payload normalized and queued for scoring.",
        "webhook",
    )
    add_activity(
        db,
        lead.id,
        "score",
        f"AI score {lead.score} · {lead.temperature.upper()}",
        lead.ai_summary,
        "ai",
    )

    if lead.temperature == "hot":
        _route_hot(db, lead)
    else:
        _route_cold(db, lead)

    db.commit()
    db.refresh(lead)
    return lead


def _route_hot(db: Session, lead: Lead) -> None:
    lead.crm_synced = True
    lead.status = "crm_synced"
    add_activity(
        db,
        lead.id,
        "crm",
        "Pushed to Northline CRM",
        f"Contact created under {AGENT}. Pipeline stage: New Qualified Buyer.",
        "crm",
    )

    subject = f"{lead.first_name}, I pulled a short list in {lead.city}"
    body = (
        f"Hi {lead.first_name},\n\n"
        f"Sarah Chen here from Northline Realty. I just received your inquiry "
        f"({lead.property_interest} in {lead.city}, {lead.region}).\n\n"
        f"Based on a {lead.timeline} timeline"
        f"{' and your pre-approval' if lead.preapproved else ''}, "
        "I can walk you through 3–5 properties that actually fit — not a dump of MLS links.\n\n"
        "I held two slots on my calendar:\n"
        "• Tomorrow 10:00 AM\n"
        "• Tomorrow 4:30 PM\n\n"
        "Reply with a time (or grab the link) and I’ll send the packet beforehand.\n\n"
        "— Sarah Chen\nNorthline Realty | Austin & Toronto\n"
        f"{FROM_EMAIL} · (512) 555-0148"
    )
    db.add(
        EmailLog(
            lead_id=lead.id,
            to_address=lead.email,
            subject=subject,
            body=body,
            sequence="intro",
        )
    )
    add_activity(db, lead.id, "email", "Intro email sent", subject, "email")

    starts = utcnow() + timedelta(hours=22)
    appt = Appointment(
        lead_id=lead.id,
        starts_at=starts,
        title=f"Buyer consult · {lead.first_name} {lead.last_name}",
        location="Northline private office / video",
        status="held" if lead.score >= 82 else "offered",
    )
    db.add(appt)
    db.flush()
    if appt.status == "held":
        lead.status = "appointment_booked"
        add_activity(
            db,
            lead.id,
            "calendar",
            "Appointment booked",
            f"{appt.title} · {starts.strftime('%b %d, %Y %H:%M')} UTC",
            "calendar",
        )
    else:
        lead.status = "awaiting_booking"
        add_activity(
            db,
            lead.id,
            "calendar",
            "Calendar holds created",
            "Two consult slots reserved pending client confirmation.",
            "calendar",
        )


def _route_cold(db: Session, lead: Lead) -> None:
    lead.nurture_enrolled = True
    lead.next_follow_up = utcnow() + timedelta(days=2)
    lead.status = "nurture_day_0"
    add_activity(
        db,
        lead.id,
        "nurture",
        "Enrolled in 14-day nurture",
        "Sequence: market snapshot (now) → neighborhood brief (day 2) → private listing drop (day 7).",
        "nurture",
    )
    subject = f"{lead.city} market snapshot — no pressure"
    body = (
        f"Hi {lead.first_name},\n\n"
        "Thanks for reaching out to Northline. You’re not in a rush, and that’s fine — "
        "most of our private clients start with a 10-minute market snapshot.\n\n"
        f"I’ll send you a short {lead.city} brief: price movement, days on market, "
        "and what actually sells in your budget range.\n\n"
        "If something interesting lists, you’ll see it before it hits the portals.\n\n"
        "— Sarah Chen\nNorthline Realty"
    )
    db.add(
        EmailLog(
            lead_id=lead.id,
            to_address=lead.email,
            subject=subject,
            body=body,
            sequence="nurture_0",
        )
    )
    add_activity(db, lead.id, "email", "Nurture email sent", subject, "email")
    add_activity(
        db,
        lead.id,
        "followup",
        "Follow-up scheduled",
        f"Next touch {lead.next_follow_up.strftime('%b %d')} — neighborhood brief.",
        "nurture",
    )
