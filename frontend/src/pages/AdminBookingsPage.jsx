import { useCallback, useEffect, useState } from "react";
import { Loader2, Search } from "lucide-react";
import Navbar from "../components/Navbar";
import { extractApiError } from "../services/api";
import { adminFetchBookings, adminUpdateBookingStatus } from "../services/bookingService";

export default function AdminBookingsPage() {
  const [bookings, setBookings] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadBookings = useCallback(async () => {
    setLoading(true);
    try {
      const data = await adminFetchBookings({ status: statusFilter, search });
      setBookings(data);
    } catch (err) {
      setError(extractApiError(err, "Unable to fetch bookings."));
    } finally {
      setLoading(false);
    }
  }, [statusFilter, search]);

  useEffect(() => {
    loadBookings();
  }, [loadBookings]);

  const handleStatusChange = async (bookingId, newStatus) => {
    setError("");
    setNotice("");
    try {
      await adminUpdateBookingStatus(bookingId, newStatus);
      setNotice(`Booking updated to ${newStatus}.`);
      await loadBookings();
    } catch (err) {
      setError(extractApiError(err, "Failed to update booking status."));
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-3xl font-bold text-white">Booking Management</h1>
            <p className="mt-1 text-sm text-slate-400">
              Approve reservations, start pickups, complete returns, and handle cancellations.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-3 py-2">
              <Search className="h-4 w-4 text-slate-400" />
              <input
                type="text"
                placeholder="Booking code or driver..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="bg-transparent text-sm text-white placeholder-slate-500 focus:outline-none"
              />
            </div>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
            >
              <option value="">All Statuses</option>
              {["Pending", "Confirmed", "Active", "Completed", "Cancelled"].map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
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

        <div className="mt-8 overflow-x-auto rounded-2xl border border-slate-800 bg-slate-900/70">
          {loading ? (
            <div className="flex items-center justify-center py-16 text-slate-400">
              <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
              Loading bookings...
            </div>
          ) : (
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 bg-slate-950/70 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-4 py-3.5">Booking</th>
                  <th className="px-4 py-3.5">Vehicle</th>
                  <th className="px-4 py-3.5">Driver</th>
                  <th className="px-4 py-3.5">Window</th>
                  <th className="px-4 py-3.5">Total</th>
                  <th className="px-4 py-3.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {bookings.map((b) => (
                  <tr key={b.id} className="hover:bg-slate-900/90">
                    <td className="px-4 py-4 font-mono text-xs font-bold text-blue-400">
                      {b.booking_code}
                    </td>
                    <td className="px-4 py-4">
                      <p className="font-semibold text-white">
                        {b.vehicle?.brand} {b.vehicle?.model}
                      </p>
                      <p className="text-xs text-slate-400">{b.pickup_location?.city}</p>
                    </td>
                    <td className="px-4 py-4 text-xs text-slate-300">
                      <p>{b.driver_name}</p>
                      <p className="text-slate-400">{b.driver_licence_number}</p>
                    </td>
                    <td className="px-4 py-4 text-xs text-slate-300">
                      <p>{new Date(b.pickup_datetime).toLocaleDateString()}</p>
                      <p className="text-slate-400">
                        to {new Date(b.return_datetime).toLocaleDateString()}
                      </p>
                    </td>
                    <td className="px-4 py-4 font-semibold text-white">
                      ₹{Number(b.total_amount).toLocaleString("en-IN")}
                    </td>
                    <td className="px-4 py-4">
                      <select
                        value={b.status}
                        onChange={(e) => handleStatusChange(b.id, e.target.value)}
                        className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                      >
                        {["Pending", "Confirmed", "Active", "Completed", "Cancelled"].map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </main>
    </div>
  );
}
