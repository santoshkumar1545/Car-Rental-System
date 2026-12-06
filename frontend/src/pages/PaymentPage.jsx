import { useEffect, useState } from "react";
import { CreditCard, Loader2, Lock, ShieldCheck } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import { useAuth } from "../context/AuthContext";
import { extractApiError } from "../services/api";
import { fetchBookingById } from "../services/bookingService";
import {
  createRazorpayOrder,
  recordPaymentFailure,
  verifyRazorpayPayment,
} from "../services/paymentService";

const PAYMENT_METHODS = ["UPI", "Debit Card", "Credit Card", "Net Banking"];

function loadRazorpayScript() {
  return new Promise((resolve) => {
    if (window.Razorpay) {
      resolve(true);
      return;
    }
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);
    document.body.appendChild(script);
  });
}

export default function PaymentPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [booking, setBooking] = useState(null);
  const [method, setMethod] = useState("UPI");
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchBookingById(id)
      .then(setBooking)
      .catch((err) => setError(extractApiError(err, "Unable to load booking for payment.")))
      .finally(() => setLoading(false));
  }, [id]);

  const handlePayNow = async () => {
    if (!booking) return;
    setError("");
    setProcessing(true);

    try {
      const order = await createRazorpayOrder(booking.id, method);
      const loaded = await loadRazorpayScript();
      if (!loaded || !window.Razorpay) {
        setError("Unable to load Razorpay Checkout script. Check your network connection.");
        setProcessing(false);
        return;
      }

      const rzp = new window.Razorpay({
        key: order.key_id,
        amount: order.amount_paise,
        currency: order.currency,
        name: "DriveEase Rentals",
        description: `Reservation ${order.booking_code}`,
        order_id: order.order_id,
        prefill: {
          name: user?.full_name || booking.driver_name,
          email: user?.email || "",
          contact: user?.phone_number || booking.driver_phone,
        },
        handler: async (response) => {
          try {
            await verifyRazorpayPayment({
              booking_id: booking.id,
              razorpay_order_id: response.razorpay_order_id,
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_signature: response.razorpay_signature,
              payment_method: method,
            });
            navigate(`/bookings/${booking.id}/confirmation`, { replace: true });
          } catch (err) {
            setError(extractApiError(err, "Payment verification failed."));
          } finally {
            setProcessing(false);
          }
        },
        modal: {
          ondismiss: async () => {
            await recordPaymentFailure({
              booking_id: booking.id,
              razorpay_order_id: order.order_id,
              failure_reason: "Customer closed Razorpay checkout window.",
            }).catch(() => {});
            setError("Payment was cancelled before completion.");
            setProcessing(false);
          },
        },
      });

      rzp.on("payment.failed", async (resp) => {
        const reason = resp?.error?.description || "Gateway payment failed.";
        await recordPaymentFailure({
          booking_id: booking.id,
          razorpay_order_id: order.order_id,
          failure_reason: reason,
        }).catch(() => {});
        setError(reason);
        setProcessing(false);
      });

      rzp.open();
    } catch (err) {
      setError(extractApiError(err, "Could not initiate Razorpay checkout."));
      setProcessing(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-2xl px-4 py-12 sm:px-6">
        {loading ? (
          <div className="flex items-center justify-center py-20 text-slate-400">
            <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
            Loading payment details...
          </div>
        ) : !booking ? (
          <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 p-6 text-sm text-rose-300">
            {error || "Booking not found."}
          </div>
        ) : (
          <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-8 shadow-2xl">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-xs font-semibold uppercase tracking-wider text-blue-400">
                  Razorpay Test Mode Checkout
                </span>
                <h1 className="mt-1 text-2xl font-bold text-white">
                  Pay for {booking.booking_code}
                </h1>
              </div>
              <Lock className="h-6 w-6 text-emerald-400" />
            </div>

            {error && (
              <div className="mt-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
                {error}
              </div>
            )}

            <div className="mt-6 rounded-2xl border border-slate-800 bg-slate-950/70 p-5">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-bold text-white">
                    {booking.vehicle?.brand} {booking.vehicle?.model}
                  </p>
                  <p className="text-xs text-slate-400">
                    {new Date(booking.pickup_datetime).toLocaleDateString()} →{" "}
                    {new Date(booking.return_datetime).toLocaleDateString()}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-2xl font-extrabold text-white">
                    ₹{Number(booking.total_amount).toLocaleString("en-IN")}
                  </p>
                  <p className="text-xs text-slate-400">incl. refundable deposit & GST</p>
                </div>
              </div>
            </div>

            <div className="mt-6">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Preferred Payment Method
              </p>
              <div className="mt-3 grid grid-cols-2 gap-3">
                {PAYMENT_METHODS.map((item) => (
                  <button
                    key={item}
                    type="button"
                    onClick={() => setMethod(item)}
                    className={`rounded-xl border px-4 py-3 text-left text-sm font-medium transition ${
                      method === item
                        ? "border-blue-500 bg-blue-500/15 text-white"
                        : "border-slate-800 bg-slate-950 text-slate-300 hover:border-slate-700"
                    }`}
                  >
                    {item}
                  </button>
                ))}
              </div>
            </div>

            <div className="mt-6 flex items-center gap-2 text-xs text-slate-400">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              <span>
                DriveEase never stores raw card numbers or CVV. Payments are verified via Razorpay
                HMAC-SHA256 signatures.
              </span>
            </div>

            <div className="mt-6 flex flex-wrap gap-3">
              {booking.status === "Pending" ? (
                <button
                  type="button"
                  disabled={processing}
                  onClick={handlePayNow}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:opacity-60"
                >
                  {processing ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <CreditCard className="h-4 w-4" />
                  )}
                  <span>
                    {processing
                      ? "Processing..."
                      : `Pay ₹${Number(booking.total_amount).toLocaleString("en-IN")} Now`}
                  </span>
                </button>
              ) : (
                <Link
                  to={`/bookings/${booking.id}/invoice`}
                  className="inline-flex flex-1 items-center justify-center rounded-xl bg-emerald-600 px-5 py-3 text-sm font-semibold text-white"
                >
                  Booking {booking.status} — View Invoice
                </Link>
              )}
              <Link
                to={`/bookings/${booking.id}/confirmation`}
                className="rounded-xl border border-slate-700 px-4 py-3 text-sm font-medium text-slate-300 hover:bg-slate-800"
              >
                Back
              </Link>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
