"""ReportLab PDF generator for DriveEase invoices and digital rental agreements."""
from io import BytesIO
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.agreement import RentalAgreement
from app.models.booking import Booking
from app.models.inspection import Inspection
from app.models.payment import Invoice, Payment
from app.models.user import User


def _format_inr(amount) -> str:
    return f"INR {float(amount or 0):,.2f}"


def build_invoice_pdf_bytes(
    booking: Booking,
    invoice: Invoice,
    payment: Optional[Payment],
    customer: User,
) -> bytes:
    """Render a branded DriveEase PDF invoice into bytes."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DriveEaseTitle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=colors.HexColor("#1d4ed8"),
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "Sub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
    )
    section_style = ParagraphStyle(
        "Section",
        parent=styles["Heading3"],
        fontSize=11,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=8,
        spaceAfter=4,
    )

    elements = []

    header_table = Table(
        [
            [
                Paragraph("<b>DriveEase</b><br/><font size='9' color='#475569'>Smart Car Rental Management Platform</font>", title_style),
                Paragraph(
                    f"<b>TAX INVOICE</b><br/>Invoice #: {invoice.invoice_number}<br/>"
                    f"Issued: {invoice.issued_at.strftime('%Y-%m-%d %H:%M UTC')}",
                    styles["Normal"],
                ),
            ]
        ],
        colWidths=[100 * mm, 74 * mm],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, 0), 1.2, colors.HexColor("#cbd5e1")),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
            ]
        )
    )
    elements.append(header_table)
    elements.append(Spacer(1, 10))

    vehicle_label = (
        f"{booking.vehicle.brand} {booking.vehicle.model} ({booking.vehicle.manufacturing_year}) "
        f"- {booking.vehicle.registration_number}"
        if booking.vehicle
        else f"Vehicle #{booking.vehicle_id}"
    )
    pickup_hub = booking.pickup_location.name if booking.pickup_location else f"Hub #{booking.pickup_location_id}"
    return_hub = booking.return_location.name if booking.return_location else f"Hub #{booking.return_location_id}"

    rental_days = (booking.pricing_breakdown_json or {}).get("rental_days", 1)

    elements.append(Paragraph("Customer & Reservation Details", section_style))
    meta_rows = [
        ["Customer Name", customer.full_name, "Booking ID", booking.booking_code],
        ["Email", customer.email, "Booking Status", booking.status],
        ["Phone", customer.phone_number or booking.driver_phone, "Rental Duration", f"{rental_days} day(s)"],
        ["Vehicle", vehicle_label, "Driver Licence", booking.driver_licence_number],
        ["Pickup Hub", f"{pickup_hub} ({booking.pickup_datetime.strftime('%Y-%m-%d %H:%M')})",
         "Return Hub", f"{return_hub} ({booking.return_datetime.strftime('%Y-%m-%d %H:%M')})"],
    ]
    meta_table = Table(meta_rows, colWidths=[28 * mm, 60 * mm, 28 * mm, 58 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f1f5f9")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(meta_table)
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("Charges Breakdown", section_style))
    charge_rows = [
        ["Description", "Amount"],
        ["Base Rental Charges", _format_inr(booking.base_rental_amount)],
        ["Dynamic Pricing Adjustment", _format_inr(booking.dynamic_pricing_adjustment)],
        ["Trip Protection Insurance", _format_inr(booking.insurance_amount)],
        ["Platform Service Fee", _format_inr(booking.service_fee)],
        ["Coupon & Loyalty Discounts", f"-{_format_inr(invoice.discount_amount)}"],
        ["GST (18%)", _format_inr(invoice.tax_amount)],
        ["Refundable Security Deposit", _format_inr(booking.security_deposit)],
        ["Total Amount", _format_inr(invoice.total_amount)],
    ]
    charge_table = Table(charge_rows, colWidths=[124 * mm, 50 * mm])
    charge_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#eff6ff")),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 0), (-1, -1), 6),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
            ]
        )
    )
    elements.append(charge_table)
    elements.append(Spacer(1, 10))

    pay_status = payment.status if payment else "Unpaid / Pending"
    txn_id = (payment.transaction_id or payment.gateway_payment_id or "N/A") if payment else "N/A"
    pay_method = (payment.payment_method or "N/A") if payment else "N/A"

    elements.append(Paragraph("Payment Information", section_style))
    elements.append(
        Paragraph(
            f"Payment Status: <b>{pay_status}</b> &nbsp;|&nbsp; Method: <b>{pay_method}</b> &nbsp;|&nbsp; "
            f"Transaction ID: <b>{txn_id}</b>",
            sub_style,
        )
    )
    elements.append(Spacer(1, 12))
    elements.append(
        Paragraph(
            "Thank you for choosing DriveEase. Security deposit is refunded post return inspection.",
            sub_style,
        )
    )

    doc.build(elements)
    return buffer.getvalue()


def build_inspection_pdf_bytes(booking: Booking, inspection: Inspection) -> bytes:
    """Render a downloadable digital vehicle inspection report PDF."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm)
    styles = getSampleStyleSheet()

    vehicle_label = (
        f"{booking.vehicle.brand} {booking.vehicle.model} ({booking.vehicle.registration_number})"
        if booking.vehicle
        else f"Vehicle #{inspection.vehicle_id}"
    )

    elements = [
        Paragraph("<b>DriveEase Digital Vehicle Inspection Report</b>", styles["Heading1"]),
        Paragraph(
            f"Inspection #{inspection.id} | Type: <b>{inspection.inspection_type.upper()}</b> | "
            f"Timestamp: {inspection.inspected_at.strftime('%Y-%m-%d %H:%M UTC')}",
            styles["Normal"],
        ),
        Spacer(1, 10),
    ]

    rows = [
        ["Booking Code", booking.booking_code, "Vehicle", vehicle_label],
        ["Odometer Reading", f"{inspection.odometer_reading} km", "Fuel Level", f"{inspection.fuel_level_percent}%"],
        ["Exterior Condition", inspection.exterior_condition, "Interior Condition", inspection.interior_condition],
    ]
    tbl = Table(rows, colWidths=[34 * mm, 52 * mm, 34 * mm, 54 * mm])
    tbl.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f1f5f9")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(tbl)
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("<b>Scratches & Damage Notes</b>", styles["Heading3"]))
    elements.append(
        Paragraph(inspection.scratches_damages_notes or "No new scratches or damages reported.", styles["Normal"])
    )
    elements.append(Spacer(1, 8))

    if inspection.checklist_json:
        elements.append(Paragraph("<b>Inspection Checklist</b>", styles["Heading3"]))
        for item, passed in inspection.checklist_json.items():
            status_lbl = "PASS" if passed else "ISSUE"
            elements.append(
                Paragraph(f"- {item.replace('_', ' ').title()}: <b>{status_lbl}</b>", styles["Normal"])
            )

    doc.build(elements)
    return buffer.getvalue()


def save_invoice_pdf(
    invoice_dir: str,
    booking: Booking,
    invoice: Invoice,
    payment: Optional[Payment],
    customer: User,
) -> Path:
    """Generate and persist the invoice PDF to disk."""
    target_dir = Path(invoice_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    file_path = target_dir / f"{invoice.invoice_number}.pdf"
    pdf_bytes = build_invoice_pdf_bytes(booking, invoice, payment, customer)
    file_path.write_bytes(pdf_bytes)
    return file_path


def build_rental_agreement_pdf_bytes(
    booking: Booking,
    agreement: RentalAgreement,
    customer: User,
) -> bytes:
    """Render a downloadable digital rental agreement PDF."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm)
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("<b>DriveEase Digital Rental Agreement</b>", styles["Heading1"]),
        Paragraph(
            f"Agreement #: {agreement.agreement_number} | Booking ID: {booking.booking_code} | "
            f"Terms Version: {agreement.terms_version}",
            styles["Normal"],
        ),
        Spacer(1, 10),
        Paragraph(
            f"<b>Lessee:</b> {customer.full_name} ({customer.email})<br/>"
            f"<b>Driver Licence:</b> {booking.driver_licence_number}<br/>"
            f"<b>Vehicle:</b> {booking.vehicle.brand} {booking.vehicle.model} ({booking.vehicle.registration_number})<br/>"
            f"<b>Pickup:</b> {booking.pickup_datetime.strftime('%Y-%m-%d %H:%M UTC')}<br/>"
            f"<b>Return:</b> {booking.return_datetime.strftime('%Y-%m-%d %H:%M UTC')}",
            styles["Normal"],
        ),
        Spacer(1, 10),
        Paragraph("<b>Terms & Conditions</b>", styles["Heading3"]),
        Paragraph(agreement.terms_text.replace("\n", "<br/>"), styles["Normal"]),
        Spacer(1, 12),
        Paragraph(
            f"Accepted Digitally: {'Yes' if agreement.accepted_by_customer else 'Pending'}"
            + (
                f" at {agreement.accepted_at.strftime('%Y-%m-%d %H:%M UTC')}"
                if agreement.accepted_at
                else ""
            ),
            styles["Normal"],
        ),
    ]
    doc.build(elements)
    return buffer.getvalue()


def build_inspection_pdf_bytes(booking: Booking, inspection: Inspection) -> bytes:
    """Render a downloadable digital vehicle inspection report PDF."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm)
    styles = getSampleStyleSheet()

    vehicle_label = (
        f"{booking.vehicle.brand} {booking.vehicle.model} ({booking.vehicle.registration_number})"
        if booking.vehicle
        else f"Vehicle #{inspection.vehicle_id}"
    )

    elements = [
        Paragraph("<b>DriveEase Digital Vehicle Inspection Report</b>", styles["Heading1"]),
        Paragraph(
            f"Inspection #{inspection.id} | Type: <b>{inspection.inspection_type.upper()}</b> | "
            f"Timestamp: {inspection.inspected_at.strftime('%Y-%m-%d %H:%M UTC')}",
            styles["Normal"],
        ),
        Spacer(1, 10),
    ]

    rows = [
        ["Booking Code", booking.booking_code, "Vehicle", vehicle_label],
        ["Odometer Reading", f"{inspection.odometer_reading} km", "Fuel Level", f"{inspection.fuel_level_percent}%"],
        ["Exterior Condition", inspection.exterior_condition, "Interior Condition", inspection.interior_condition],
    ]
    tbl = Table(rows, colWidths=[34 * mm, 52 * mm, 34 * mm, 54 * mm])
    tbl.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f1f5f9")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(tbl)
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("<b>Scratches & Damage Notes</b>", styles["Heading3"]))
    elements.append(
        Paragraph(inspection.scratches_damages_notes or "No new scratches or damages reported.", styles["Normal"])
    )
    elements.append(Spacer(1, 8))

    if inspection.checklist_json:
        elements.append(Paragraph("<b>Inspection Checklist</b>", styles["Heading3"]))
        for item, passed in inspection.checklist_json.items():
            status_lbl = "PASS" if passed else "ISSUE"
            elements.append(
                Paragraph(f"- {item.replace('_', ' ').title()}: <b>{status_lbl}</b>", styles["Normal"])
            )

    doc.build(elements)
    return buffer.getvalue()
