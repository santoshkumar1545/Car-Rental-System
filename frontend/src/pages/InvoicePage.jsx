import { useEffect, useState } from "react";
import { Download, FileText, Loader2 } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import { extractApiError } from "../services/api";
import { fetchBookingById } from "../services/bookingService";
import {
  downloadAgreementPdf,
  downloadInvoicePdf,
  fetchInvoiceByBooking,
} from "../services/paymentService";

export default function InvoicePage() {
  const { id } = useParams();
  const [booking, setBooking] = useState(null);
  const [invoice, setInvoice] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([fetchBookingById(id), fetchInvoiceByBooking(id)])
      .then(([b, inv]) => {
        setBooking(b);
        setInvoice(inv);
      })
      .catch((err) => setError(extractApiError(err, "Invoice is not available yet.")))
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
        {loading ? (
          <div className="flex items-center justify-center py-20 text-slate-400">
            <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
            Generating invoice...
          </div>
        ) : error ? (
          <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 p-6 text-center text-sm text-rose-300">
            {error}
          </div>
        ) : (
          booking &&
          invoice && (
            <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-8 shadow-2xl">
              <div className="flex flex-col gap-4 border-b border-slate-800 pb-6 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider text-blue-400">
                    DriveEase Tax Invoice
                  </span>
                  <h1 className="mt-1 text-2xl font-extrabold text-white">
                    {invoice.invoice_number}
                  </h1>
                  <p className="text-xs text-slate-400">
                    Booking: {booking.booking_code} • Issued:{" "}
                    {new Date(invoice.issued_at).toLocaleString()}
                  </p>
                </div>

                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      downloadInvoicePdf(booking.id, `${invoice.invoice_number}.pdf`)
                    }
                    className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2.5 text-xs font-semibold text-white hover:bg-blue-500"
                  >
                    <Download className="h-4 w-4" />
                    Download Invoice PDF
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      downloadAgreementPdf(booking.id, `Agreement-${booking.booking_code}.pdf`)
                    }
                    className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-950 px-4 py-2.5 text-xs font-semibold text-slate-200 hover:border-blue-500"
                  >
                    <FileText className="h-4 w-4" />
                    Rental Agreement PDF
                  </button>
                </div>
              </div>

              <div className="mt-6 space-y-2.5 text-sm">
                <div className="flex justify-between text-slate-300">
                  <span>Rental + Insurance + Service Subtotal</span>
                  <span>₹{Number(invoice.subtotal).toLocaleString("en-IN")}</span>
                </div>
                <div className="flex justify-between text-emerald-300">
                  <span>Total Discounts</span>
                  <span>-₹{Number(invoice.discount_amount).toLocaleString("en-IN")}</span>
                </div>
                <div className="flex justify-between text-slate-300">
                  <span>GST (18%)</span>
                  <span>₹{Number(invoice.tax_amount).toLocaleString("en-IN")}</span>
                </div>
                <div className="flex justify-between text-slate-300">
                  <span>Refundable Security Deposit</span>
                  <span>₹{Number(booking.security_deposit).toLocaleString("en-IN")}</span>
                </div>
                <div className="flex justify-between border-t border-slate-800 pt-3 text-lg font-extrabold text-white">
                  <span>Total Amount</span>
                  <span>₹{Number(invoice.total_amount).toLocaleString("en-IN")}</span>
                </div>
              </div>

              <div className="mt-6">
                <Link
                  to="/bookings"
                  className="text-sm font-semibold text-blue-400 hover:text-blue-300"
                >
                  ← Back to My Bookings
                </Link>
              </div>
            </div>
          )
        )}
      </main>
    </div>
  );
}
