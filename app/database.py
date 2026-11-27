from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

DATABASE_URL = "sqlite:///./leadloom.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(160))
    phone: Mapped[str] = mapped_column(String(40), default="")

    city: Mapped[str] = mapped_column(String(80))
    region: Mapped[str] = mapped_column(String(80))
    country: Mapped[str] = mapped_column(String(40))

    budget_min: Mapped[int] = mapped_column(Integer, default=0)
    budget_max: Mapped[int] = mapped_column(Integer, default=0)
    timeline: Mapped[str] = mapped_column(String(40))
    preapproved: Mapped[bool] = mapped_column(Boolean, default=False)
    property_interest: Mapped[str] = mapped_column(String(80))
    source: Mapped[str] = mapped_column(String(80))
    message: Mapped[str] = mapped_column(Text, default="")

    score: Mapped[int] = mapped_column(Integer, default=0)
    temperature: Mapped[str] = mapped_column(String(16), default="cold")
    status: Mapped[str] = mapped_column(String(40), default="new")
    ai_summary: Mapped[str] = mapped_column(Text, default="")
    ai_reasons: Mapped[str] = mapped_column(Text, default="[]")

    assigned_agent: Mapped[str] = mapped_column(String(80), default="Sarah Chen")
    crm_synced: Mapped[bool] = mapped_column(Boolean, default=False)
    nurture_enrolled: Mapped[bool] = mapped_column(Boolean, default=False)
    next_follow_up: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    lead_id: Mapped[int] = mapped_column(Integer, index=True)
    kind: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(200))
    detail: Mapped[str] = mapped_column(Text, default="")
    channel: Mapped[str] = mapped_column(String(40), default="system")


class EmailLog(Base):
    __tablename__ = "emails"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    lead_id: Mapped[int] = mapped_column(Integer, index=True)
    to_address: Mapped[str] = mapped_column(String(160))
    subject: Mapped[str] = mapped_column(String(240))
    body: Mapped[str] = mapped_column(Text)
    sequence: Mapped[str] = mapped_column(String(40), default="intro")


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    lead_id: Mapped[int] = mapped_column(Integer, index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime)
    title: Mapped[str] = mapped_column(String(200))
    location: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(40), default="booked")


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
