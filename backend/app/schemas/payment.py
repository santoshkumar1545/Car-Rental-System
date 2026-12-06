"""Pydantic schemas for Razorpay payments, refunds, invoices, and rental agreements."""
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


VALID_PAYMENT_METHODS = {"UPI", "Debit Card", "Credit Card", "Net Banking"}


class PaymentOrderCreateRequest(BaseModel):
    """Create a Razorpay test-mode order for a pending booking."""

    booking_id: int = Field(..., gt=0)
    payment_method: str = "UPI"

    @field_validator("payment_method")
    @classmethod
    def check_method(cls, v: str) -> str:
        if v not in VALID_PAYMENT_METHODS:
            raise ValueError(
                f"Payment method must be one of: {', '.join(sorted(VALID_PAYMENT_METHODS))}."
            )
        return v


class PaymentOrderOut(BaseModel):
    """Razorpay order details passed to frontend Checkout."""

    payment_id: int
    booking_id: int
    booking_code: str
    gateway: str
    order_id: str
    amount_paise: int
    amount_inr: Decimal
    currency: str
    key_id: str


class PaymentVerifyRequest(BaseModel):
    """Razorpay checkout callback payload verified server-side via HMAC-SHA256."""

    booking_id: int = Field(..., gt=0)
    razorpay_order_id: str = Field(..., min_length=5, max_length=120)
    razorpay_payment_id: str = Field(..., min_length=5, max_length=120)
    razorpay_signature: str = Field(..., min_length=10, max_length=255)
    payment_method: Optional[str] = None

    @field_validator("payment_method")
    @classmethod
    def check_method(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_PAYMENT_METHODS:
            raise ValueError("Invalid payment method.")
        return v


class PaymentFailureRequest(BaseModel):
    """Record a failed or abandoned payment attempt."""

    booking_id: int = Field(..., gt=0)
    razorpay_order_id: Optional[str] = None
    failure_reason: str = Field(..., min_length=3, max_length=500)


class RefundRequest(BaseModel):
    """Admin refund initiation payload."""

    refund_amount: Optional[Decimal] = Field(default=None, gt=0)
    notes: Optional[str] = Field(default=None, max_length=300)


class PaymentOut(BaseModel):
    """Safe payment transaction record (never contains raw card details)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: int
    user_id: int
    gateway: str
    gateway_order_id: Optional[str] = None
    gateway_payment_id: Optional[str] = None
    transaction_id: Optional[str] = None
    payment_method: Optional[str] = None
    amount: Decimal
    currency: str
    payment_type: str
    status: str
    refund_amount: Decimal
    refund_reference_id: Optional[str] = None
    failure_reason: Optional[str] = None
    paid_at: Optional[datetime] = None
    created_at: datetime


class InvoiceOut(BaseModel):
    """Invoice metadata returned to user or admin."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_number: str
    booking_id: int
    payment_id: Optional[int] = None
    subtotal: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    pdf_file_path: Optional[str] = None
    issued_at: datetime


class RentalAgreementOut(BaseModel):
    """Digital rental agreement metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    agreement_number: str
    booking_id: int
    terms_version: str
    terms_text: str
    accepted_by_customer: bool
    accepted_at: Optional[datetime] = None
    pdf_file_path: Optional[str] = None
    created_at: datetime
