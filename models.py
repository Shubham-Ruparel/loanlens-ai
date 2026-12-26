"""Pydantic data models shared across LoanLens AI."""
from pydantic import BaseModel, Field


class LoanOffer(BaseModel):
    """Structured loan terms extracted from a KFS / loan document. None means not stated."""

    lender: str | None = Field(
        default=None,
        description="Bank, NBFC, or lending app name stated in the document.",
    )
    principal: float | None = Field(
        default=None,
        description="Sanctioned loan principal amount in INR (numbers only, no commas).",
    )
    annual_rate: float | None = Field(
        default=None,
        description="Nominal annual interest rate as a percentage number (e.g., 12.0 for 12%).",
    )
    tenure_months: int | None = Field(
        default=None,
        description="Total loan repayment tenure in months (convert years to months if needed).",
    )
    processing_fee: float | None = Field(
        default=None,
        description="Processing fee in INR excluding GST, if stated as a rupee amount.",
    )
    gst: float | None = Field(
        default=None,
        description="GST charged on processing or upfront fees in INR, if stated.",
    )
    late_payment_charge: str | None = Field(
        default=None,
        description="Late payment fee, penal interest, or bounce charge wording.",
    )
    prepayment_charge: str | None = Field(
        default=None,
        description="Foreclosure / prepayment charge or lock-in condition.",
    )
    red_flags: list[str] = Field(
        default_factory=list,
        description="Short plain-English warnings for high fees, penalties, or unfavourable clauses.",
    )
    required_docs: list[str] = Field(
        default_factory=list,
        description="List of documents explicitly mentioned as required, if any.",
    )
    source_clause: str | None = Field(
        default=None,
        description="Short note citing page/section/clause where core rates or fees appear.",
    )
    confidence: float = Field(
        default=0.8,
        ge=0.0,
        le=1.0,
        description="Estimated extraction confidence from 0.0 (unclear) to 1.0 (clearly printed).",
    )