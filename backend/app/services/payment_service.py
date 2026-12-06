"""Razorpay payment integration, HMAC verification, refunds, invoices, and rental agreements."""
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import hmac
import secrets
from typing import List, Optional

from fastapi import HTTPException, status
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config.settings import Settings
from app.models.agreement import RentalAgreement
from app.models.booking import Booking, BookingStatusHistory
from app.models.payment import Invoice, Payment
from app.models.user import User
from app.schemas.payment import (
    InvoiceOut,
    PaymentFailureRequest,
    PaymentOrderCreateRequest,
    PaymentOrderOut,
    PaymentOut,
    PaymentVerifyRequest,
    RefundRequest,
    RentalAgreementOut,
)
from app.services.booking_guard import BookingConflictError, assert_no_overlapping_booking
from app.services.pdf_service import build_rental_agreement_pdf_bytes, save_invoice_pdf

STANDARD_AGREEMENT_TERMS = (
    "1. Vehicle must be operated solely by the verified driver listed on this booking.\n"
    "2. Smoking, racing, sub-leasing, and carrying hazardous cargo are strictly prohibited.\n"
    "3. Renter agrees to return the vehicle at the designated hub on or before return_datetime.\n"
    "4. Security deposit covers traffic fines, unapproved overtime, or post-trip damage beyond wear.\n"
    "5. Emergency roadside support is available 24/7 via the DriveEase customer portal."
)


def _load_booking_for_payment(db: Session, booking_id: int) -> Booking:
    booking = (
        db.execute(
            select(Booking)
            .where(Booking.id == booking_id)
            .options(
                joinedload(Booking.vehicle),
                joinedload(Booking.pickup_location),
                joinedload(Booking.return_location),
                joinedload(Booking.user),
            )
        )
        .unique()
        .scalar_one_or_none()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found.")
    return booking


def _ensure_invoice_and_agreement(
    db: Session,
    booking: Booking,
    payment: Optional[Payment],
    settings: Settings,
) -> tuple[Invoice, RentalAgreement]:
    invoice = db.execute(
        select(Invoice).where(Invoice.booking_id == booking.id)
    ).scalar_one_or_none()
    if invoice is None:
        inv_num = f"INV-{datetime.now(timezone.utc).year}-{secrets.token_hex(3).upper()}"
        total_discount = Decimal(booking.discount_amount) + Decimal(booking.loyalty_discount_amount)
        subtotal = (
            Decimal(booking.base_rental_amount)
            + Decimal(booking.dynamic_pricing_adjustment)
            + Decimal(booking.insurance_amount)
            + Decimal(booking.service_fee)
        )
        invoice = Invoice(
            invoice_number=inv_num,
            booking_id=booking.id,
            payment_id=payment.id if payment else None,
            subtotal=subtotal,
            tax_amount=booking.tax_amount,
            discount_amount=total_discount,
            total_amount=booking.total_amount,
        )
        db.add(invoice)
        db.flush()

    pdf_path = save_invoice_pdf(
        settings.INVOICE_DIR, booking, invoice, payment, booking.user
    )
    invoice.pdf_file_path = str(pdf_path)

    agreement = db.execute(
        select(RentalAgreement).where(RentalAgreement.booking_id == booking.id)
    ).scalar_one_or_none()
    if agreement is None:
        agr_num = f"AGR-{datetime.now(timezone.utc).year}-{secrets.token_hex(3).upper()}"
        agreement = RentalAgreement(
            agreement_number=agr_num,
            booking_id=booking.id,
            user_id=booking.user_id,
            vehicle_id=booking.vehicle_id,
            terms_version="1.0",
            terms_text=STANDARD_AGREEMENT_TERMS,
            accepted_by_customer=True,
            accepted_at=datetime.now(timezone.utc),
        )
        db.add(agreement)
        db.flush()

    db.commit()
    db.refresh(invoice)
    db.refresh(agreement)
    return invoice, agreement


def create_razorpay_order(
    db: Session,
    user: User,
    payload: PaymentOrderCreateRequest,
    settings: Settings,
) -> PaymentOrderOut:
    """Create a real Razorpay test-mode order for a pending booking."""
    if not settings.razorpay_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay test-mode credentials (RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET) are not configured.",
        )

    booking = _load_booking_for_payment(db, payload.booking_id)
    if user.role != "admin" and booking.user_id != user.id:
        raise HTTPException(status_code=403, detail="Unauthorized access to this booking.")
    if booking.status != "Pending":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot initiate payment for a booking in {booking.status} status.",
        )

    try:
        assert_no_overlapping_booking(
            db,
            booking.vehicle_id,
            booking.pickup_datetime,
            booking.return_datetime,
            exclude_booking_id=booking.id,
        )
    except BookingConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    amount_paise = int(Decimal(booking.total_amount) * 100)
    try:
        rp_response = httpx.post(
            "https://api.razorpay.com/v1/orders",
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
            json={
                "amount": amount_paise,
                "currency": "INR",
                "receipt": booking.booking_code,
                "notes": {"booking_id": str(booking.id), "user_id": str(user.id)},
            },
            timeout=12.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to reach Razorpay order API.",
        ) from exc

    if rp_response.status_code not in (200, 201):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Razorpay rejected order creation ({rp_response.status_code}).",
        )

    order_json = rp_response.json()
    order_id = order_json["id"]

    payment = Payment(
        booking_id=booking.id,
        user_id=user.id,
        gateway="razorpay",
        gateway_order_id=order_id,
        payment_method=payload.payment_method,
        amount=booking.total_amount,
        currency="INR",
        payment_type="booking",
        status="Pending",
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)

    return PaymentOrderOut(
        payment_id=payment.id,
        booking_id=booking.id,
        booking_code=booking.booking_code,
        gateway="razorpay",
        order_id=order_id,
        amount_paise=amount_paise,
        amount_inr=booking.total_amount,
        currency="INR",
        key_id=settings.RAZORPAY_KEY_ID,
    )


def verify_razorpay_payment(
    db: Session,
    user: User,
    payload: PaymentVerifyRequest,
    settings: Settings,
) -> PaymentOut:
    """Verify Razorpay HMAC-SHA256 signature, confirm booking, and issue PDF invoice."""
    if not settings.razorpay_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay credentials are not configured.",
        )

    booking = _load_booking_for_payment(db, payload.booking_id)
    if user.role != "admin" and booking.user_id != user.id:
        raise HTTPException(status_code=403, detail="Unauthorized access to this booking.")

    payment = db.execute(
        select(Payment).where(
            Payment.booking_id == booking.id,
            Payment.gateway_order_id == payload.razorpay_order_id,
        )
    ).scalar_one_or_none()
    if payment is None:
        raise HTTPException(status_code=404, detail="Matching payment order not found.")

    if payment.status == "Success":
        return PaymentOut.model_validate(payment)

    message = f"{payload.razorpay_order_id}|{payload.razorpay_payment_id}".encode("utf-8")
    expected_sig = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode("utf-8"),
        message,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected_sig, payload.razorpay_signature):
        payment.status = "Failed"
        payment.failure_reason = "Razorpay HMAC signature verification failed."
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payment signature verification failed.",
        )

    try:
        assert_no_overlapping_booking(
            db,
            booking.vehicle_id,
            booking.pickup_datetime,
            booking.return_datetime,
            exclude_booking_id=booking.id,
        )
    except BookingConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    now = datetime.now(timezone.utc)
    payment.gateway_payment_id = payload.razorpay_payment_id
    payment.gateway_signature = payload.razorpay_signature
    payment.transaction_id = payload.razorpay_payment_id
    if payload.payment_method:
        payment.payment_method = payload.payment_method
    payment.status = "Success"
    payment.paid_at = now

    if booking.status == "Pending":
        old_status = booking.status
        booking.status = "Confirmed"
        db.add(
            BookingStatusHistory(
                booking_id=booking.id,
                old_status=old_status,
                new_status="Confirmed",
                changed_by_user_id=user.id,
                remarks=f"Payment verified ({payment.transaction_id}).",
            )
        )

    db.commit()
    db.refresh(payment)
    db.refresh(booking)

    _ensure_invoice_and_agreement(db, booking, payment, settings)
    return PaymentOut.model_validate(payment)


def record_payment_failure(
    db: Session, user: User, payload: PaymentFailureRequest
) -> PaymentOut:
    """Record a gateway checkout failure without leaking card details."""
    booking = _load_booking_for_payment(db, payload.booking_id)
    if user.role != "admin" and booking.user_id != user.id:
        raise HTTPException(status_code=403, detail="Unauthorized access.")

    payment = None
    if payload.razorpay_order_id:
        payment = db.execute(
            select(Payment).where(
                Payment.booking_id == booking.id,
                Payment.gateway_order_id == payload.razorpay_order_id,
            )
        ).scalar_one_or_none()

    if payment is None:
        payment = Payment(
            booking_id=booking.id,
            user_id=user.id,
            gateway="razorpay",
            gateway_order_id=payload.razorpay_order_id,
            amount=booking.total_amount,
            currency="INR",
            payment_type="booking",
            status="Failed",
            failure_reason=payload.failure_reason.strip(),
        )
        db.add(payment)
    else:
        payment.status = "Failed"
        payment.failure_reason = payload.failure_reason.strip()

    db.commit()
    db.refresh(payment)
    return PaymentOut.model_validate(payment)


def process_refund(
    db: Session,
    admin_user: User,
    payment_id: int,
    payload: RefundRequest,
    settings: Settings,
) -> PaymentOut:
    """Admin-initiated refund through Razorpay gateway."""
    if not settings.razorpay_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay credentials are not configured.",
        )

    payment = db.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment record not found.")
    if payment.status != "Success" or not payment.gateway_payment_id:
        raise HTTPException(status_code=400, detail="Only successful gateway payments can be refunded.")

    refund_amt = payload.refund_amount or payment.amount
    if refund_amt > payment.amount:
        raise HTTPException(status_code=400, detail="Refund amount cannot exceed original payment.")

    amount_paise = int(refund_amt * 100)
    try:
        rp_res = httpx.post(
            f"https://api.razorpay.com/v1/payments/{payment.gateway_payment_id}/refund",
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
            json={"amount": amount_paise, "notes": {"reason": payload.notes or "DriveEase refund"}},
            timeout=12.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Unable to reach Razorpay refund API.") from exc

    if rp_res.status_code not in (200, 201):
        raise HTTPException(
            status_code=502,
            detail=f"Razorpay refund failed ({rp_res.status_code}).",
        )

    refund_json = rp_res.json()
    payment.refund_amount = refund_amt
    payment.refund_reference_id = refund_json.get("id")
    payment.status = "Refunded" if refund_amt == payment.amount else "Partially Refunded"

    booking = db.get(Booking, payment.booking_id)
    if booking:
        booking.refund_status = "Processed"
        db.add(
            BookingStatusHistory(
                booking_id=booking.id,
                old_status=booking.status,
                new_status=booking.status,
                changed_by_user_id=admin_user.id,
                remarks=f"Refund of ₹{refund_amt} processed ({payment.refund_reference_id}).",
            )
        )

    db.commit()
    db.refresh(payment)
    return PaymentOut.model_validate(payment)


def list_my_payments(db: Session, user_id: int) -> List[PaymentOut]:
    rows = (
        db.execute(
            select(Payment).where(Payment.user_id == user_id).order_by(Payment.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [PaymentOut.model_validate(p) for p in rows]


def list_all_payments(db: Session) -> List[PaymentOut]:
    rows = db.execute(select(Payment).order_by(Payment.created_at.desc())).scalars().all()
    return [PaymentOut.model_validate(p) for p in rows]


def get_invoice_for_booking(
    db: Session, booking_id: int, actor: User, settings: Settings
) -> tuple[Invoice, Booking, Optional[Payment]]:
    booking = _load_booking_for_payment(db, booking_id)
    if actor.role != "admin" and booking.user_id != actor.id:
        raise HTTPException(status_code=403, detail="Unauthorized access to this invoice.")
    if booking.status in ("Pending", "Cancelled"):
        # Still allow invoice if a successful payment exists
        paid = db.execute(
            select(Payment).where(Payment.booking_id == booking.id, Payment.status == "Success")
        ).scalar_one_or_none()
        if paid is None:
            raise HTTPException(
                status_code=400,
                detail="Invoice is available once payment is confirmed.",
            )
    else:
        paid = db.execute(
            select(Payment).where(Payment.booking_id == booking.id, Payment.status == "Success")
        ).scalar_one_or_none()

    invoice, _agreement = _ensure_invoice_and_agreement(db, booking, paid, settings)
    return invoice, booking, paid


def list_my_invoices(db: Session, user_id: int) -> List[InvoiceOut]:
    rows = (
        db.execute(
            select(Invoice)
            .join(Booking, Booking.id == Invoice.booking_id)
            .where(Booking.user_id == user_id)
            .order_by(Invoice.issued_at.desc())
        )
        .scalars()
        .all()
    )
    return [InvoiceOut.model_validate(i) for i in rows]


def get_agreement_pdf_bytes(
    db: Session, booking_id: int, actor: User, settings: Settings
) -> tuple[str, bytes]:
    booking = _load_booking_for_payment(db, booking_id)
    if actor.role != "admin" and booking.user_id != actor.id:
        raise HTTPException(status_code=403, detail="Unauthorized access.")
    paid = db.execute(
        select(Payment).where(Payment.booking_id == booking.id, Payment.status == "Success")
    ).scalar_one_or_none()
    _invoice, agreement = _ensure_invoice_and_agreement(db, booking, paid, settings)
    pdf_bytes = build_rental_agreement_pdf_bytes(booking, agreement, booking.user)
    return agreement.agreement_number, pdf_bytes
