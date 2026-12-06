import { useCallback, useEffect, useState } from "react";
import { Calendar, Clock, Loader2, XCircle } from "lucide-react";
import { Link } from "react-router-dom";
import Navbar from "../components/Navbar";
import { extractApiError } from "../services/api";
import { cancelBooking, extendBooking, fetchMyBookings } from "../services/bookingService";

const STATUS_BADGE = {
  Pending: "border-amber-500/30 bg-amber-500/15 text-amber-300",
  Confirmed: "border-blue-500/30 bg-blue-500/15 text-blue-300",
  Active: "border-emerald-500/30 bg-emerald-500/15 text-emerald-300",
  Completed: "border-slate-600 bg-slate-800 text-slate-300",
  Cancelled: "border-rose-500/30 bg-rose-500/15 text-rose-300",
};

export default function BookingHistoryPage() {
  const [bookings, setBookings] = useState([]);
  const [activeTab, setActiveTab] = useState("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [extendTarget, setExtendTarget] = useState(null);
  const [extendHours, setExtendHours] = useState(6);
  const [cancelTarget, setCancelTarget] = useState(null);
  const [cancelReason, setCancelReason] = useState("");

  const loadBookings = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchMyBookings();
      setBookings(data);
    } catch (err) {
      setError(extractApiError(err, "Unable to load booking history."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadBookings();
  }, [loadBookings]);

  const handleExtend = async (e) => {
    e.preventDefault();
    if (!extendTarget) return;
    setError("");
    try {
      await extendBooking(extendTarget.id, Number(extendHours));
      setNotice(`Extended ${extendTarget.booking_code} by ${extendHours} hours.`);
      setExtendTarget(null);
      await loadBookings();
    } catch (err) {
      setError(extractApiError(err, "Failed to extend booking."));
    }
  };

  const handleCancel = async (e) => {
    e.preventDefault();
    if (!cancelTarget) return;
    setError("");
    try {
      const res = await cancelBooking(cancelTarget.id, cancelReason);
      setNotice(
        `Cancelled ${cancelTarget.booking_code}. Refund policy: ${res.refund_percentage}%`
      );
      setCancelTarget(null);
      setCancelReason("");
      await loadBookings();
    } catch (err) {
      setError(extractApiError(err, "Failed to cancel booking."));
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-white">My Bookings</h1>
            <p className="mt-1 text-sm text-slate-400">
              Track active trips, upcoming reservations, extensions, and refunds.
            </p>
          </div>
          <Link
            to="/cars"
            className="rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500"
          >
            New Booking
          </Link>
        </div>

        {error && (
          <div className="mt-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            {error}
          </div>
        )}
        {notice && (
          <div className="mt-5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
            {notice}
          </div>
        )}

        <div className="mt-6 flex flex-wrap gap-2">
          {["All", "Active", "Upcoming", "Completed", "Cancelled"].map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setActiveTab(tab)}
              className={`rounded-full px-4 py-1.5 text-xs font-semibold transition ${
                activeTab === tab
                  ? "bg-blue-600 text-white"
                  : "border border-slate-800 bg-slate-900 text-slate-300 hover:border-slate-700"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        {extendTarget && (
          <form
            onSubmit={handleExtend}
            className="mt-6 rounded-2xl border border-blue-500/30 bg-slate-900 p-5"
          >
            <h2 className="text-base font-bold text-white">
              Extend Rental: {extendTarget.booking_code}
            </h2>
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <input
                type="number"
                min="1"
                max="168"
                value={extendHours}
                onChange={(e) => setExtendHours(e.target.value)}
                className="w-28 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
              <span className="text-sm text-slate-400">additional hours</span>
              <button
                type="submit"
                className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white"
              >
                Confirm Extension
              </button>
              <button
                type="button"
                onClick={() => setExtendTarget(null)}
                className="text-xs text-slate-400 hover:text-white"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        {cancelTarget && (
          <form
            onSubmit={handleCancel}
            className="mt-6 rounded-2xl border border-rose-500/30 bg-slate-900 p-5"
          >
            <h2 className="text-base font-bold text-white">
              Cancel Booking: {cancelTarget.booking_code}
            </h2>
            <p className="mt-1 text-xs text-slate-400">
              Policy: 100% refund ≥48h prior, 75% refund 24–48h prior, 50% refund &lt;24h prior.
            </p>
            <div className="mt-3 flex flex-col gap-3 sm:flex-row">
              <input
                type="text"
                required
                minLength={3}
                placeholder="Reason for cancellation..."
                value={cancelReason}
                onChange={(e) => setCancelReason(e.target.value)}
                className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white"
              />
              <button
                type="submit"
                className="rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white"
              >
                Confirm Cancellation
              </button>
              <button
                type="button"
                onClick={() => setCancelTarget(null)}
                className="text-xs text-slate-400 hover:text-white"
              >
                Keep Booking
              </button>
            </div>
          </form>
        )}

        {loading ? (
          <div className="flex items-center justify-center py-20 text-slate-400">
            <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
            Loading reservations...
          </div>
        ) : bookings.length === 0 ? (
          <div className="mt-10 rounded-3xl border border-dashed border-slate-800 bg-slate-900/40 p-14 text-center">
            <Calendar className="mx-auto h-12 w-12 text-slate-600" />
            <h2 className="mt-4 text-lg font-semibold text-white">No bookings yet</h2>
            <p className="mt-1 text-sm text-slate-400">
              Explore our fleet and reserve your first DriveEase vehicle.
            </p>
          </div>
        ) : (
          <div className="mt-8 space-y-4">
            {bookings
              .filter((b) => {
                if (activeTab === "All") return true;
                if (activeTab === "Upcoming") {
                  return b.status === "Pending" || b.status === "Confirmed";
                }
                return b.status === activeTab;
              })
              .map((b) => (
              <div
                key={b.id}
                className="flex flex-col gap-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-6 lg:flex-row lg:items-center lg:justify-between"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span className="font-mono text-sm font-bold text-blue-400">
                      {b.booking_code}
                    </span>
                    <span
                      className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
                        STATUS_BADGE[b.status] || STATUS_BADGE.Pending
                      }`}
                    >
                      {b.status}
                    </span>
                    {b.refund_status !== "None" && (
                      <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-xs text-slate-300">
                        Refund: {b.refund_status}
                      </span>
                    )}
                  </div>
                  <h3 className="text-lg font-bold text-white">
                    {b.vehicle?.brand} {b.vehicle?.model}
                  </h3>
                  <p className="text-xs text-slate-400">
                    {b.pickup_location?.city} → {b.return_location?.city} •{" "}
                    {new Date(b.pickup_datetime).toLocaleString()} to{" "}
                    {new Date(b.return_datetime).toLocaleString()}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  <div className="mr-2 text-right">
                    <p className="text-lg font-extrabold text-white">
                      ₹{Number(b.total_amount).toLocaleString("en-IN")}
                    </p>
                    <p className="text-[11px] text-slate-400">incl. deposit & GST</p>
                  </div>

                  <Link
                    to={`/bookings/${b.id}/confirmation`}
                    className="rounded-xl border border-slate-700 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:border-blue-500"
                  >
                    Details
                  </Link>

                  {b.status === "Pending" && (
                    <Link
                      to={`/bookings/${b.id}/pay`}
                      className="rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-500"
                    >
                      Pay Now
                    </Link>
                  )}

                  {(b.status === "Confirmed" || b.status === "Active" || b.status === "Completed") && (
                    <>
                      <Link
                        to={`/bookings/${b.id}/invoice`}
                        className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-xs font-semibold text-emerald-300"
                      >
                        Invoice PDF
                      </Link>
                      <Link
                        to={`/bookings/${b.id}/inspection`}
                        className="rounded-xl border border-slate-700 px-3 py-2 text-xs font-semibold text-slate-200 hover:border-blue-500"
                      >
                        Inspection
                      </Link>
                    </>
                  )}

                  {(b.status === "Confirmed" || b.status === "Active") && (
                    <button
                      type="button"
                      onClick={() => setExtendTarget(b)}
                      className="inline-flex items-center gap-1 rounded-xl border border-blue-500/40 bg-blue-500/10 px-3 py-2 text-xs font-semibold text-blue-300"
                    >
                      <Clock className="h-3.5 w-3.5" />
                      Extend
                    </button>
                  )}

                  {(b.status === "Pending" || b.status === "Confirmed") && (
                    <button
                      type="button"
                      onClick={() => setCancelTarget(b)}
                      className="inline-flex items-center gap-1 rounded-xl border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs font-semibold text-rose-300"
                    >
                      <XCircle className="h-3.5 w-3.5" />
                      Cancel
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
