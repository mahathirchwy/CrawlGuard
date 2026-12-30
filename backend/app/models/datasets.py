from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    industry: Mapped[str] = mapped_column(String(120), nullable=False)
    headquarters: Mapped[str] = mapped_column(String(160), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)

    employees: Mapped[list["Employee"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    job_postings: Mapped[list["JobPosting"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    website_technologies: Mapped[list["WebsiteTechnology"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    mobile_apps: Mapped[list["MobileApp"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    developer_repositories: Mapped[list["DeveloperRepository"]] = relationship(back_populates="company", cascade="all, delete-orphan")


class CompanyDatasetRecord(Base):
    __abstract__ = True

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    company_id: Mapped[UUID] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), index=True, nullable=False)
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)


class Employee(CompanyDatasetRecord):
    __tablename__ = "employees"
    __table_args__ = (UniqueConstraint("company_id", "email", name="uq_employee_company_email"),)

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    company: Mapped[Company] = relationship(back_populates="employees")


class JobPosting(CompanyDatasetRecord):
    __tablename__ = "job_postings"

    title: Mapped[str] = mapped_column(String(180), nullable=False)
    location: Mapped[str] = mapped_column(String(160), nullable=False)
    posted_on: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="open", nullable=False)
    company: Mapped[Company] = relationship(back_populates="job_postings")


class WebsiteTechnology(CompanyDatasetRecord):
    __tablename__ = "website_technologies"
    __table_args__ = (UniqueConstraint("company_id", "technology", name="uq_company_technology"),)

    technology: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    detected_on: Mapped[date] = mapped_column(Date, nullable=False)
    company: Mapped[Company] = relationship(back_populates="website_technologies")


class MobileApp(CompanyDatasetRecord):
    __tablename__ = "mobile_apps"
    __table_args__ = (UniqueConstraint("platform", "store_id", name="uq_app_platform_store_id"),)

    name: Mapped[str] = mapped_column(String(180), nullable=False)
    platform: Mapped[str] = mapped_column(String(40), nullable=False)
    store_id: Mapped[str] = mapped_column(String(140), nullable=False)
    company: Mapped[Company] = relationship(back_populates="mobile_apps")


class DeveloperRepository(CompanyDatasetRecord):
    __tablename__ = "developer_repositories"
    __table_args__ = (UniqueConstraint("company_id", "name", name="uq_company_repository"),)

    name: Mapped[str] = mapped_column(String(180), nullable=False)
    language: Mapped[str] = mapped_column(String(80), nullable=False)
    stars: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    company: Mapped[Company] = relationship(back_populates="developer_repositories")
