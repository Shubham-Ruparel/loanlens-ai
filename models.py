"""Validated PDF extraction result. Missing fields stay unknown."""
from pydantic import BaseModel, ConfigDict, Field


class LoanOffer(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    lender: str | None = None
    principal: float | None = Field(None, ge=1000)
    annual_rate: float | None = Field(None, ge=0)
    tenure_months: int | None = Field(None, ge=1, le=600)
    processing_fee: float | None = Field(None, ge=0)
    gst: float | None = Field(None, ge=0)
    late_payment_charge: str | None = None
    prepayment_charge: str | None = None
    red_flags: list[str] = Field(default_factory=list)
    required_docs: list[str] = Field(default_factory=list)
    source_clause: str | None = None
    confidence: float | None = Field(None, ge=0, le=1)
