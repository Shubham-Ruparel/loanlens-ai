from pydantic import BaseModel


class LoanOffer(BaseModel):
    """Fields read from a loan document. None means not found."""
    lender: str | None = None
    principal: float | None = None
    annual_rate: float | None = None
    tenure_months: int | None = None
    processing_fee: float | None = None
    gst: float | None = None
    late_payment_charge: str | None = None
    prepayment_charge: str | None = None
    red_flags: list[str] = []
