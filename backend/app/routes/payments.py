"""Payment, refund, PDF invoice, and digital rental agreement routes."""
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.settings import Settings, get_settings
from app.middleware.auth import get_current_user, require_admin
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.payment import (
    InvoiceOut,
    PaymentFailureRequest,
    PaymentOrderCreateRequest,
    PaymentOrderOut,
    PaymentOut,
    PaymentVerifyRequest,
    RefundRequest,
)
from app.services import payment_service

router = APIRouter(prefix="/payments", tags=["Payments & Invoices"])


@router.post(
    "/create-order",
    response_model=ApiResponse[PaymentOrderOut],
    summary="Create Razorpay test-mode payment order",
)
def create_order(
    payload: PaymentOrderCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[PaymentOrderOut]:
    data = payment_service.create_razorpay_order(db, current_user, payload, settings)
    return ApiResponse[PaymentOrderOut](
        success=True, message="Razorpay order created.", data=data
    )


@router.post(
    "/verify",
    response_model=ApiResponse[PaymentOut],
    summary="Verify Razorpay HMAC signature and confirm booking",
)
def verify_payment(
    payload: PaymentVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[PaymentOut]:
    data = payment_service.verify_razorpay_payment(db, current_user, payload, settings)
    return ApiResponse[PaymentOut](
        success=True, message="Payment verified and booking confirmed.", data=data
    )


@router.post(
    "/record-failure",
    response_model=ApiResponse[PaymentOut],
    summary="Record a failed gateway payment attempt",
)
def record_failure(
    payload: PaymentFailureRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[PaymentOut]:
    data = payment_service.record_payment_failure(db, current_user, payload)
    return ApiResponse[PaymentOut](
        success=True, message="Payment failure recorded.", data=data
    )


@router.get(
    "/me",
    response_model=ApiResponse[List[PaymentOut]],
    summary="Get payment history for current customer",
)
def get_my_payments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[List[PaymentOut]]:
    data = payment_service.list_my_payments(db, current_user.id)
    return ApiResponse[List[PaymentOut]](
        success=True, message="Payment history retrieved.", data=data
    )


@router.get(
    "/invoices/me",
    response_model=ApiResponse[List[InvoiceOut]],
    summary="List invoices for current customer",
)
def get_my_invoices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[List[InvoiceOut]]:
    data = payment_service.list_my_invoices(db, current_user.id)
    return ApiResponse[List[InvoiceOut]](
        success=True, message="Invoices retrieved.", data=data
    )


@router.get(
    "/invoices/{booking_id}",
    response_model=ApiResponse[InvoiceOut],
    summary="Get invoice metadata for a booking",
)
def get_invoice(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[InvoiceOut]:
    invoice, _booking, _payment = payment_service.get_invoice_for_booking(
        db, booking_id, current_user, settings
    )
    return ApiResponse[InvoiceOut](
        success=True,
        message="Invoice retrieved.",
        data=InvoiceOut.model_validate(invoice),
    )


@router.get(
    "/invoices/{booking_id}/pdf",
    summary="Download PDF invoice for a confirmed booking",
)
def download_invoice_pdf(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    invoice, _booking, _payment = payment_service.get_invoice_for_booking(
        db, booking_id, current_user, settings
    )
    pdf_bytes = Path(invoice.pdf_file_path).read_bytes()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{invoice.invoice_number}.pdf"'
        },
    )


@router.get(
    "/agreements/{booking_id}/pdf",
    summary="Download digital rental agreement PDF",
)
def download_agreement_pdf(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    agr_num, pdf_bytes = payment_service.get_agreement_pdf_bytes(
        db, booking_id, current_user, settings
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{agr_num}.pdf"'},
    )


@router.get(
    "",
    response_model=ApiResponse[List[PaymentOut]],
    summary="Admin: List all payments",
)
def admin_list_payments(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[List[PaymentOut]]:
    data = payment_service.list_all_payments(db)
    return ApiResponse[List[PaymentOut]](
        success=True, message="All payments retrieved.", data=data
    )


@router.post(
    "/{payment_id}/refund",
    response_model=ApiResponse[PaymentOut],
    summary="Admin: Initiate refund through Razorpay",
)
def admin_refund_payment(
    payment_id: int,
    payload: RefundRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[PaymentOut]:
    data = payment_service.process_refund(db, admin_user, payment_id, payload, settings)
    return ApiResponse[PaymentOut](
        success=True, message="Refund processed successfully.", data=data
    )
