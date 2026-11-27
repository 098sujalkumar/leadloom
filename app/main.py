import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import Activity, Appointment, EmailLog, Lead, SessionLocal, init_db
from app.pipeline import ingest_lead
from app.seed import seed_if_empty

ROOT = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(ROOT / "templates"))

app = FastAPI(title="Leadloom · Northline Realty")
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.on_event("startup")
def startup() -> None:
    init_db()
    seed_if_empty()


class LeadWebhook(BaseModel):
    first_name: str
    last_name: str = ""
    email: str
    phone: str = ""
    city: str
    region: str = Field(description="State or province, e.g. TX or ON")
    country: str = "US"
    budget_min: int = 0
    budget_max: int = 0
    timeline: str = "3-6 months"
    preapproved: bool = False
    property_interest: str = "house"
    source: str = "website"
    message: str = ""


def _ops_context(db: Session, request: Request) -> dict:
    leads = db.query(Lead).order_by(Lead.created_at.desc()).all()
    emails = db.query(EmailLog).order_by(EmailLog.created_at.desc()).limit(20).all()
    appts = db.query(Appointment).order_by(Appointment.starts_at.asc()).all()
    hot = sum(1 for lead in leads if lead.temperature == "hot")
    cold = len(leads) - hot
    booked = sum(1 for lead in leads if lead.status == "appointment_booked")
    return {
        "request": request,
        "leads": leads,
        "emails": emails,
        "appointments": appts,
        "stats": {
            "leads": len(leads),
            "hot": hot,
            "cold": cold,
            "booked": booked,
            "emails": db.query(EmailLog).count(),
        },
        "now": datetime.utcnow(),
    }


@app.get("/", response_class=HTMLResponse)
def marketing_site(request: Request):
    return templates.TemplateResponse("site.html", {"request": request})


@app.get("/ops", response_class=HTMLResponse)
def ops_home(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse("ops.html", _ops_context(db, request))


@app.get("/ops/leads/{lead_id}", response_class=HTMLResponse)
def ops_lead(lead_id: int, request: Request, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        return RedirectResponse("/ops", status_code=302)
    activities = (
        db.query(Activity).filter(Activity.lead_id == lead_id).order_by(Activity.created_at.asc()).all()
    )
    emails = db.query(EmailLog).filter(EmailLog.lead_id == lead_id).order_by(EmailLog.created_at.asc()).all()
    appts = db.query(Appointment).filter(Appointment.lead_id == lead_id).all()
    reasons = json.loads(lead.ai_reasons or "[]")
    ctx = _ops_context(db, request)
    ctx.update(
        {
            "lead": lead,
            "activities": activities,
            "lead_emails": emails,
            "lead_appts": appts,
            "reasons": reasons,
        }
    )
    return templates.TemplateResponse("lead.html", ctx)


@app.post("/inquire")
def inquire(
    first_name: str = Form(...),
    last_name: str = Form(""),
    email: str = Form(...),
    phone: str = Form(""),
    city: str = Form(...),
    region: str = Form(...),
    country: str = Form("US"),
    budget_max: int = Form(0),
    timeline: str = Form("3-6 months"),
    preapproved: Optional[str] = Form(None),
    property_interest: str = Form("house"),
    message: str = Form(""),
    db: Session = Depends(get_db),
):
    lead = ingest_lead(
        db,
        {
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone": phone,
            "city": city,
            "region": region,
            "country": country,
            "budget_min": 0,
            "budget_max": budget_max,
            "timeline": timeline,
            "preapproved": preapproved in {"on", "true", "1", "yes"},
            "property_interest": property_interest,
            "source": "website",
            "message": message,
        },
    )
    return RedirectResponse(f"/thanks?id={lead.id}", status_code=303)


@app.get("/thanks", response_class=HTMLResponse)
def thanks(request: Request, id: int = 0):
    return templates.TemplateResponse("thanks.html", {"request": request, "lead_id": id})


@app.post("/webhooks/lead")
def webhook_lead(payload: LeadWebhook, db: Session = Depends(get_db)):
    lead = ingest_lead(db, payload.model_dump())
    return {
        "ok": True,
        "lead_id": lead.id,
        "score": lead.score,
        "temperature": lead.temperature,
        "status": lead.status,
        "summary": lead.ai_summary,
        "next": "crm + email + calendar" if lead.temperature == "hot" else "nurture + follow-up",
    }


@app.post("/demo/fire")
def demo_fire(db: Session = Depends(get_db)):
    sample = {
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
        "preapproved": True,
        "property_interest": "house",
        "source": "zillow",
        "message": "Pre-approved. Ready to buy. Want a tour this week in East Austin.",
    }
    lead = ingest_lead(db, sample)
    return RedirectResponse(f"/ops/leads/{lead.id}", status_code=303)


@app.get("/api/leads")
def api_leads(db: Session = Depends(get_db)):
    leads = db.query(Lead).order_by(Lead.created_at.desc()).all()
    return [
        {
            "id": lead.id,
            "name": f"{lead.first_name} {lead.last_name}",
            "city": lead.city,
            "score": lead.score,
            "temperature": lead.temperature,
            "status": lead.status,
            "source": lead.source,
        }
        for lead in leads
    ]


@app.get("/health")
def health():
    return JSONResponse({"ok": True, "client": "Northline Realty"})
