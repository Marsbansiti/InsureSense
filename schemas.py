"""Strict JSON contracts for a fictional customer and their optional debit history."""

from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Profile(Contract):
    consent: bool
    coverage: Literal["unknown", "private", "employer", "none", "public"] = "unknown"
    sessions: int | None = Field(None, ge=0, le=90)
    views: int | None = Field(None, ge=0, le=30)
    saved: int | None = Field(None, ge=0, le=1)
    days: int | None = Field(None, ge=0, le=90)

    @model_validator(mode="after")
    def require_activity(self):
        if self.consent and self.coverage in ("none", "public"):
            if None in (self.sessions, self.views, self.saved, self.days):
                raise ValueError(
                    "Supply sessions, views, saved and days for an interest estimate"
                )
        return self


class Scenario(Profile):
    description: str | None = Field(None, min_length=1, max_length=120)


def iso_day(value):
    if isinstance(value, date):
        return value
    if isinstance(value, str) and len(value) == 10:
        day = date.fromisoformat(value)
        if value == day.isoformat():
            return day
    raise ValueError("Expected YYYY-MM-DD")


class Debit(Contract):
    reference: str = Field(min_length=1, max_length=32, pattern=r"^[a-zA-Z0-9_-]+$")
    date_posted: date
    description: str = Field(min_length=1, max_length=120)
    vnd: int = Field(gt=0, le=10**12)
    _day = field_validator("date_posted", mode="before")(iso_day)


class History(Profile):
    as_of: date
    debits: list[Debit] = Field(max_length=500)
    _day = field_validator("as_of", mode="before")(iso_day)

    @model_validator(mode="after")
    def unique_references(self):
        if len({d.reference for d in self.debits}) != len(self.debits):
            raise ValueError("Duplicate debit reference")
        return self


class Review(Contract):
    action: Literal["compare", "supplement", "confirm", "covered", "blocked"]
    probability: float | None
    priority: bool
    contributions: list[float] | None


class Decision(Review):
    payment_probability: float | None
    likely_healthcare: bool | None


class HistoryReview(Review):
    reviewed_debits: int | None
    likely_payments: int | None
    estimated_vnd: int | None
    matches_scenario: bool | None
