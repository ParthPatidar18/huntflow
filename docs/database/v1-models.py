"""
V1 database models for an applicant-tracking / recruiting CRM system.

Tables: companies, jobs, people, applications, activities

Design notes
------------
- Surrogate bigint PKs for v1 simplicity. Swap to UUID (postgresql.UUID
  server_default=text("gen_random_uuid()")) when you need client-generated
  IDs or multi-region write availability.
- Timestamps are timezone-aware and server-defaulted so the DB is the
  source of truth, not the application clock.
- `activities` is intentionally polymorphic-lite (three nullable FKs +
  a CHECK constraint) rather than a generic (entity_type, entity_id)
  design, so referential integrity is enforced by the DB in v1.
"""

from datetime import datetime
from enum import Enum as PyEnum
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# --------------------------------------------------------------------------
# Enums
# --------------------------------------------------------------------------

class EmploymentType(PyEnum):
    full_time = "full_time"
    part_time = "part_time"
    contract = "contract"
    internship = "internship"


class JobStatus(PyEnum):
    draft = "draft"
    open = "open"
    filled = "filled"
    closed = "closed"


class ApplicationStatus(PyEnum):
    applied = "applied"
    screening = "screening"
    interview = "interview"
    offer = "offer"
    hired = "hired"
    rejected = "rejected"
    withdrawn = "withdrawn"


class ActivityType(PyEnum):
    note = "note"
    email = "email"
    call = "call"
    interview = "interview"
    status_change = "status_change"
    other = "other"


# --------------------------------------------------------------------------
# companies
# --------------------------------------------------------------------------

class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    website: Mapped[Optional[str]] = mapped_column(String(255))
    industry: Mapped[Optional[str]] = mapped_column(String(100))
    size: Mapped[Optional[str]] = mapped_column(String(50))
    location: Mapped[Optional[str]] = mapped_column(String(255))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    jobs: Mapped[list["Job"]] = relationship(back_populates="company")
    people: Mapped[list["Person"]] = relationship(back_populates="current_company")
    activities: Mapped[list["Activity"]] = relationship(back_populates="company")

    __table_args__ = (
        Index("ix_companies_name", "name"),
    )

    def __repr__(self) -> str:
        return f"<Company id={self.id} name={self.name!r}>"


# --------------------------------------------------------------------------
# jobs
# --------------------------------------------------------------------------

class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    location: Mapped[Optional[str]] = mapped_column(String(255))
    employment_type: Mapped[Optional[EmploymentType]] = mapped_column(
        Enum(EmploymentType, name="employment_type")
    )
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, name="job_status"), default=JobStatus.open, server_default="open"
    )
    salary_min: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    salary_max: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    url: Mapped[Optional[str]] = mapped_column(String(500))
    posted_at: Mapped[Optional[datetime]]

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    company: Mapped["Company"] = relationship(back_populates="jobs")
    applications: Mapped[list["Application"]] = relationship(back_populates="job")

    __table_args__ = (
        Index("ix_jobs_company_id", "company_id"),
        Index("ix_jobs_status", "status"),
        Index("ix_jobs_company_id_status", "company_id", "status"),
        CheckConstraint(
            "salary_min IS NULL OR salary_max IS NULL OR salary_min <= salary_max",
            name="ck_jobs_salary_range",
        ),
    )

    def __repr__(self) -> str:
        return f"<Job id={self.id} title={self.title!r}>"


# --------------------------------------------------------------------------
# people
# --------------------------------------------------------------------------

class Person(Base):
    __tablename__ = "people"

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500))
    current_company_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("companies.id", ondelete="SET NULL")
    )
    resume_url: Mapped[Optional[str]] = mapped_column(String(500))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    current_company: Mapped[Optional["Company"]] = relationship(back_populates="people")
    applications: Mapped[list["Application"]] = relationship(back_populates="person")
    activities: Mapped[list["Activity"]] = relationship(back_populates="person")

    __table_args__ = (
        UniqueConstraint("email", name="uq_people_email"),
        Index("ix_people_last_first", "last_name", "first_name"),
    )

    def __repr__(self) -> str:
        return f"<Person id={self.id} email={self.email!r}>"


# --------------------------------------------------------------------------
# applications
# --------------------------------------------------------------------------

class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    person_id: Mapped[int] = mapped_column(
        ForeignKey("people.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[ApplicationStatus] = mapped_column(
        Enum(ApplicationStatus, name="application_status"),
        default=ApplicationStatus.applied,
        server_default="applied",
    )
    source: Mapped[Optional[str]] = mapped_column(String(100))
    applied_at: Mapped[datetime] = mapped_column(server_default=func.now())
    notes: Mapped[Optional[str]] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    job: Mapped["Job"] = relationship(back_populates="applications")
    person: Mapped["Person"] = relationship(back_populates="applications")
    activities: Mapped[list["Activity"]] = relationship(back_populates="application")

    __table_args__ = (
        UniqueConstraint("job_id", "person_id", name="uq_applications_job_person"),
        Index("ix_applications_job_id", "job_id"),
        Index("ix_applications_person_id", "person_id"),
        Index("ix_applications_status", "status"),
    )

    def __repr__(self) -> str:
        return f"<Application id={self.id} job_id={self.job_id} person_id={self.person_id}>"


# --------------------------------------------------------------------------
# activities
# --------------------------------------------------------------------------

class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(primary_key=True)
    activity_type: Mapped[ActivityType] = mapped_column(
        Enum(ActivityType, name="activity_type"), nullable=False
    )
    subject: Mapped[Optional[str]] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(server_default=func.now())

    application_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE")
    )
    person_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("people.id", ondelete="CASCADE")
    )
    company_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE")
    )

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    application: Mapped[Optional["Application"]] = relationship(back_populates="activities")
    person: Mapped[Optional["Person"]] = relationship(back_populates="activities")
    company: Mapped[Optional["Company"]] = relationship(back_populates="activities")

    __table_args__ = (
        Index("ix_activities_application_id", "application_id"),
        Index("ix_activities_person_id", "person_id"),
        Index("ix_activities_company_id", "company_id"),
        Index("ix_activities_occurred_at", "occurred_at"),
        Index("ix_activities_activity_type", "activity_type"),
        CheckConstraint(
            "application_id IS NOT NULL OR person_id IS NOT NULL OR company_id IS NOT NULL",
            name="ck_activities_has_target",
        ),
    )

    def __repr__(self) -> str:
        return f"<Activity id={self.id} type={self.activity_type}>"
