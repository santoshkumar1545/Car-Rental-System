import { useEffect, useState } from "react";
import { Calendar, CheckCircle2, Loader2, MapPin } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import { extractApiError } from "../services/api";
import { fetchBookingById } from "../services/bookingService";

export default function BookingConfirmationPage() {
  const { id } = useParams();
  const [booking, setBooking] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchBookingById(id)
      .then(setBooking)
      .catch((err) => setError(extractApiError(err, "Unable to load booking confirmation.")))
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
        {loading ? (
          <div className="flex items-center justify-center py-20 text-slate-400">
            <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
            Loading booking details...
          </div>
        ) : error ? (
          <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 p-6 text-center text-sm text-rose-300">
            {error}
          </div>
        ) : (
          booking && (
            <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-8 shadow-2xl">
              <div className="flex items-center gap-3">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-500/15 text-emerald-400">
                  <CheckCircle2 className="h-7 w-7" />
                </div>
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider text-emerald-300">
                    Booking Status: {booking.status}
                  </span>
                  <h1 className="text-2xl font-extrabold text-white">
                    Reservation {booking.booking_code}
                  </h1>
                </div>
              </div>

              <div className="mt-6 grid gap-4 rounded-2xl border border-slate-800 bg-slate-950/70 p-5 sm:grid-cols-2">
                <div>
                  <p className="text-xs font-semibold uppercase text-slate-400">Vehicle</p>
                  <p className="mt-1 font-bold text-white">
                    {booking.vehicle?.brand} {booking.vehicle?.model}
                  </p>
                  <p className="text-xs text-slate-400">
                    {booking.vehicle?.registration_number} • {booking.vehicle?.fuel_type}
                  </p>
                </div>
                <div>
                  <p className="text-xs font-semibold uppercase text-slate-400">Driver</p>
                  <p className="mt-1 font-semibold text-white">{booking.driver_name}</p>
                  <p className="text-xs text-slate-400">Licence: {booking.driver_licence_number}</p>
                </div>
                <div>
                  <p className="flex items-center gap-1 text-xs font-semibold uppercase text-slate-400">
                    <MapPin className="h-3.5 w-3.5 text-blue-400" /> Pickup
                  </p>
                  <p className="mt-1 text-sm text-white">{booking.pickup_location?.name}</p>
                  <p className="text-xs text-slate-400">
                    {new Date(booking.pickup_datetime).toLocaleString()}
                  </p>
                </div>
                <div>
                  <p className="flex items-center gap-1 text-xs font-semibold uppercase text-slate-400">
                    <Calendar className="h-3.5 w-3.5 text-blue-400" /> Return
                  </p>
                  <p className="mt-1 text-sm text-white">{booking.return_location?.name}</p>
                  <p className="text-xs text-slate-400">
                    {new Date(booking.return_datetime).toLocaleString()}
                  </p>
                </div>
              </div>

              <div className="mt-6 space-y-2 rounded-2xl border border-slate-800 bg-slate-950/60 p-5 text-sm">
                <div className="flex justify-between text-slate-300">
                  <span>Base Rental</span>
                  <span>₹{Number(booking.base_rental_amount).toLocaleString("en-IN")}</span>
                </div>
                <div className="flex justify-between text-slate-300">
                  <span>Insurance & Service Fee</span>
                  <span>
                    ₹
                    {(Number(booking.insurance_amount) + Number(booking.service_fee)).toLocaleString(
                      "en-IN"
                    )}
                  </span>
                </div>
                {Number(booking.discount_amount) > 0 && (
                  <div className="flex justify-between text-emerald-300">
                    <span>Coupon Discount</span>
                    <span>-₹{Number(booking.discount_amount).toLocaleString("en-IN")}</span>
                  </div>
                )}
                <div className="flex justify-between text-slate-300">
                  <span>Taxes (GST)</span>
                  <span>₹{Number(booking.tax_amount).toLocaleString("en-IN")}</span>
                </div>
                <div className="flex justify-between text-slate-300">
                  <span>Security Deposit</span>
                  <span>₹{Number(booking.security_deposit).toLocaleString("en-IN")}</span>
                </div>
                <div className="flex justify-between border-t border-slate-800 pt-3 text-base font-extrabold text-white">
                  <span>Total Amount</span>
                  <span>₹{Number(booking.total_amount).toLocaleString("en-IN")}</span>
                </div>
              </div>

              <div className="mt-6 flex flex-wrap gap-3">
                {booking.status === "Pending" ? (
                  <Link
                    to={`/bookings/${booking.id}/pay`}
                    className="rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-emerald-500"
                  >
                    Complete Payment Now
                  </Link>
                ) : (
                  booking.status !== "Cancelled" && (
                    <Link
                      to={`/bookings/${booking.id}/invoice`}
                      className="rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-emerald-500"
                    >
                      View & Download PDF Invoice
                    </Link>
                  )
                )}
                <Link
                  to="/bookings"
                  className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-500"
                >
                  View My Bookings
                </Link>
                <Link
                  to="/cars"
                  className="rounded-xl border border-slate-700 px-5 py-2.5 text-sm font-medium text-slate-200 hover:bg-slate-800"
                >
                  Browse More Vehicles
                </Link>
              </div>
            </div>
          )
        )}
      </main>
    </div>
  );
}
