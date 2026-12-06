import { useCallback, useEffect, useState } from "react";
import {
  Award,
  Bell,
  Calendar,
  CarFront,
  CheckCheck,
  CreditCard,
  Heart,
  Loader2,
  Search,
  Sparkles,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import VehicleCard from "../components/VehicleCard";
import { extractApiError } from "../services/api";
import {
  fetchCustomerDashboard,
  markAllNotificationsRead,
  markNotificationRead,
} from "../services/dashboardService";
import {
  fetchCategories,
  fetchLocations,
  toggleVehicleFavourite,
} from "../services/vehicleService";

export default function CustomerDashboardPage() {
  const navigate = useNavigate();
  const [dashboard, setDashboard] = useState(null);
  const [categories, setCategories] = useState([]);
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [quickSearch, setQuickSearch] = useState({
    location_id: "",
    pickup_datetime: "",
    return_datetime: "",
    category: "",
    max_price: "",
  });

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    try {
      const [dash, cats, locs] = await Promise.all([
        fetchCustomerDashboard(),
        fetchCategories().catch(() => []),
        fetchLocations().catch(() => []),
      ]);
      setDashboard(dash);
      setCategories(cats);
      setLocations(locs);
    } catch (err) {
      setError(extractApiError(err, "Unable to load customer dashboard."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleQuickSearchSubmit = (e) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (quickSearch.location_id) params.set("location_id", quickSearch.location_id);
    if (quickSearch.category) params.set("category", quickSearch.category);
    if (quickSearch.max_price) params.set("max_price", quickSearch.max_price);
    if (quickSearch.pickup_datetime) {
      params.set("pickup_datetime", new Date(quickSearch.pickup_datetime).toISOString());
    }
    if (quickSearch.return_datetime) {
      params.set("return_datetime", new Date(quickSearch.return_datetime).toISOString());
    }
    navigate(`/cars?${params.toString()}`);
  };

  const handleReadNotification = async (id) => {
    await markNotificationRead(id);
    await loadDashboard();
  };

  const handleReadAll = async () => {
    await markAllNotificationsRead();
    await loadDashboard();
  };

  const handleToggleFav = async (vehicleId) => {
    await toggleVehicleFavourite(vehicleId);
    await loadDashboard();
  };

  const inputClass =
    "w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white focus:border-blue-500 focus:outline-none";

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100">
        <Navbar />
        <div className="flex items-center justify-center py-28 text-slate-400">
          <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
          Loading your personalized DriveEase dashboard...
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-7xl space-y-10 px-4 py-10 sm:px-6 lg:px-8">
        {error && (
          <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            {error}
          </div>
        )}

        {dashboard && (
          <>
            <section className="rounded-3xl border border-slate-800 bg-gradient-to-br from-slate-900 via-slate-900 to-blue-950/40 p-6 sm:p-8">
              <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
                <div>
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-blue-500/15 px-3 py-1 text-xs font-semibold text-blue-300">
                    <Award className="h-3.5 w-3.5 text-amber-400" />
                    {dashboard.profile.loyalty_tier} Member •{" "}
                    {dashboard.profile.total_loyalty_points} pts
                  </span>
                  <h1 className="mt-3 text-3xl font-extrabold text-white">
                    Welcome back, {dashboard.user.full_name}
                  </h1>
                  <p className="mt-1 text-sm text-slate-300">
                    Manage your active trips, upcoming pickups, saved cars, and personalized picks.
                  </p>
                </div>

                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <div className="rounded-2xl border border-slate-800 bg-slate-950/80 px-4 py-3 text-center">
                    <p className="text-xl font-extrabold text-emerald-400">
                      {dashboard.current_bookings.length}
                    </p>
                    <p className="text-[11px] text-slate-400">Active Trips</p>
                  </div>
                  <div className="rounded-2xl border border-slate-800 bg-slate-950/80 px-4 py-3 text-center">
                    <p className="text-xl font-extrabold text-blue-400">
                      {dashboard.upcoming_reservations.length}
                    </p>
                    <p className="text-[11px] text-slate-400">Upcoming</p>
                  </div>
                  <div className="rounded-2xl border border-slate-800 bg-slate-950/80 px-4 py-3 text-center">
                    <p className="text-xl font-extrabold text-rose-400">
                      {dashboard.favourite_vehicles.length}
                    </p>
                    <p className="text-[11px] text-slate-400">Favourites</p>
                  </div>
                  <div className="rounded-2xl border border-slate-800 bg-slate-950/80 px-4 py-3 text-center">
                    <p className="text-xl font-extrabold text-amber-400">
                      {dashboard.unread_notifications_count}
                    </p>
                    <p className="text-[11px] text-slate-400">Unread Alerts</p>
                  </div>
                </div>
              </div>

              <form
                onSubmit={handleQuickSearchSubmit}
                className="mt-7 grid gap-3 rounded-2xl border border-slate-800 bg-slate-950/80 p-4 sm:grid-cols-2 lg:grid-cols-6"
              >
                <div>
                  <label className="mb-1 block text-[10px] font-semibold uppercase text-slate-400">
                    Pickup Hub
                  </label>
                  <select
                    value={quickSearch.location_id}
                    onChange={(e) =>
                      setQuickSearch({ ...quickSearch, location_id: e.target.value })
                    }
                    className={inputClass}
                  >
                    <option value="">Any Hub</option>
                    {locations.map((l) => (
                      <option key={l.id} value={l.id}>
                        {l.city} — {l.code}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-[10px] font-semibold uppercase text-slate-400">
                    Pickup Date & Time
                  </label>
                  <input
                    type="datetime-local"
                    value={quickSearch.pickup_datetime}
                    onChange={(e) =>
                      setQuickSearch({ ...quickSearch, pickup_datetime: e.target.value })
                    }
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[10px] font-semibold uppercase text-slate-400">
                    Return Date & Time
                  </label>
                  <input
                    type="datetime-local"
                    value={quickSearch.return_datetime}
                    onChange={(e) =>
                      setQuickSearch({ ...quickSearch, return_datetime: e.target.value })
                    }
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[10px] font-semibold uppercase text-slate-400">
                    Category
                  </label>
                  <select
                    value={quickSearch.category}
                    onChange={(e) =>
                      setQuickSearch({ ...quickSearch, category: e.target.value })
                    }
                    className={inputClass}
                  >
                    <option value="">All Categories</option>
                    {categories.map((c) => (
                      <option key={c.id} value={c.slug}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-[10px] font-semibold uppercase text-slate-400">
                    Max Price / Day (₹)
                  </label>
                  <input
                    type="number"
                    min="500"
                    placeholder="e.g. 3500"
                    value={quickSearch.max_price}
                    onChange={(e) =>
                      setQuickSearch({ ...quickSearch, max_price: e.target.value })
                    }
                    className={inputClass}
                  />
                </div>
                <div className="flex items-end">
                  <button
                    type="submit"
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2.5 text-xs font-semibold text-white hover:bg-blue-500"
                  >
                    <Search className="h-3.5 w-3.5" />
                    Quick Search
                  </button>
                </div>
              </form>
            </section>

            {/* Personalized Recommendations */}
            <section>
              <div className="mb-4 flex items-center justify-between">
                <h2 className="flex items-center gap-2 text-xl font-bold text-white">
                  <Sparkles className="h-5 w-5 text-blue-400" />
                  Recommended For You
                </h2>
                <Link to="/cars" className="text-xs font-semibold text-blue-400 hover:text-blue-300">
                  Browse all →
                </Link>
              </div>
              <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
                {dashboard.recommended_vehicles.map((rec) => (
                  <div key={rec.vehicle.id} className="space-y-2">
                    <VehicleCard
                      vehicle={rec.vehicle}
                      isFavourite={dashboard.favourite_vehicles.some(
                        (f) => f.id === rec.vehicle.id
                      )}
                      onToggleFavourite={handleToggleFav}
                    />
                    <div className="flex flex-wrap gap-1.5 px-1">
                      {rec.match_reasons.slice(0, 2).map((reason) => (
                        <span
                          key={reason}
                          className="rounded-full bg-blue-500/10 px-2.5 py-0.5 text-[10px] font-medium text-blue-300"
                        >
                          {reason}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </section>

            {/* Current, Upcoming & Past Bookings */}
            <section className="grid gap-6 lg:grid-cols-3">
              {[
                {
                  title: "Current Rentals",
                  items: dashboard.current_bookings,
                  empty: "No active rentals right now.",
                },
                {
                  title: "Upcoming Reservations",
                  items: dashboard.upcoming_reservations,
                  empty: "No upcoming reservations.",
                },
                {
                  title: "Previous Rental History",
                  items: dashboard.previous_rentals,
                  empty: "No completed or cancelled rentals yet.",
                },
              ].map((group) => (
                <div
                  key={group.title}
                  className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5"
                >
                  <div className="mb-3 flex items-center justify-between">
                    <h3 className="flex items-center gap-2 text-base font-bold text-white">
                      <Calendar className="h-4 w-4 text-blue-400" />
                      {group.title}
                    </h3>
                    <Link to="/bookings" className="text-xs text-blue-400 hover:underline">
                      View all
                    </Link>
                  </div>
                  {group.items.length === 0 ? (
                    <p className="text-xs text-slate-500">{group.empty}</p>
                  ) : (
                    <div className="space-y-3">
                      {group.items.slice(0, 3).map((b) => (
                        <Link
                          key={b.id}
                          to={`/bookings/${b.id}/confirmation`}
                          className="block rounded-xl border border-slate-800 bg-slate-950/70 p-3 hover:border-blue-500/40"
                        >
                          <div className="flex items-center justify-between text-xs">
                            <span className="font-mono font-bold text-blue-400">
                              {b.booking_code}
                            </span>
                            <span className="text-slate-300">{b.status}</span>
                          </div>
                          <p className="mt-1 text-sm font-semibold text-white">
                            {b.vehicle?.brand} {b.vehicle?.model}
                          </p>
                          <p className="text-[11px] text-slate-400">
                            {new Date(b.pickup_datetime).toLocaleDateString()} • ₹
                            {Number(b.total_amount).toLocaleString("en-IN")}
                          </p>
                        </Link>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </section>

            {/* Notifications & Payment History */}
            <section className="grid gap-6 lg:grid-cols-2">
              <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <div className="mb-4 flex items-center justify-between">
                  <h2 className="flex items-center gap-2 text-lg font-bold text-white">
                    <Bell className="h-5 w-5 text-amber-400" />
                    Notifications
                  </h2>
                  {dashboard.unread_notifications_count > 0 && (
                    <button
                      type="button"
                      onClick={handleReadAll}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-blue-400 hover:text-blue-300"
                    >
                      <CheckCheck className="h-3.5 w-3.5" />
                      Mark all read
                    </button>
                  )}
                </div>
                {dashboard.notifications.length === 0 ? (
                  <p className="text-sm text-slate-500">You are all caught up.</p>
                ) : (
                  <div className="space-y-3">
                    {dashboard.notifications.slice(0, 5).map((n) => (
                      <div
                        key={n.id}
                        className={`rounded-xl border p-3.5 ${
                          n.is_read
                            ? "border-slate-800 bg-slate-950/50 text-slate-400"
                            : "border-blue-500/30 bg-blue-500/10 text-slate-100"
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <p className="text-sm font-semibold">{n.title}</p>
                          {!n.is_read && (
                            <button
                              type="button"
                              onClick={() => handleReadNotification(n.id)}
                              className="text-[11px] font-semibold text-blue-300 hover:underline"
                            >
                              Mark read
                            </button>
                          )}
                        </div>
                        <p className="mt-1 text-xs">{n.message}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <h2 className="mb-4 flex items-center gap-2 text-lg font-bold text-white">
                  <CreditCard className="h-5 w-5 text-emerald-400" />
                  Payment History
                </h2>
                {dashboard.payment_history.length === 0 ? (
                  <p className="text-sm text-slate-500">No payment transactions recorded yet.</p>
                ) : (
                  <div className="space-y-2.5">
                    {dashboard.payment_history.slice(0, 5).map((p) => (
                      <div
                        key={p.id}
                        className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-3 text-xs"
                      >
                        <div>
                          <p className="font-semibold text-white">
                            {p.transaction_id || p.gateway_order_id || `Payment #${p.id}`}
                          </p>
                          <p className="text-slate-400">
                            {p.payment_method || p.gateway} • {p.status}
                          </p>
                        </div>
                        <div className="text-right">
                          <p className="font-bold text-white">
                            ₹{Number(p.amount).toLocaleString("en-IN")}
                          </p>
                          {p.status === "Success" && (
                            <Link
                              to={`/bookings/${p.booking_id}/invoice`}
                              className="text-blue-400 hover:underline"
                            >
                              Invoice
                            </Link>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </section>

            {/* Favourites & Available Cars */}
            {dashboard.favourite_vehicles.length > 0 && (
              <section>
                <h2 className="mb-4 flex items-center gap-2 text-xl font-bold text-white">
                  <Heart className="h-5 w-5 text-rose-400" />
                  Your Favourite Vehicles
                </h2>
                <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
                  {dashboard.favourite_vehicles.map((v) => (
                    <VehicleCard
                      key={v.id}
                      vehicle={v}
                      isFavourite
                      onToggleFavourite={handleToggleFav}
                    />
                  ))}
                </div>
              </section>
            )}

            <section>
              <div className="mb-4 flex items-center justify-between">
                <h2 className="flex items-center gap-2 text-xl font-bold text-white">
                  <CarFront className="h-5 w-5 text-emerald-400" />
                  Available Cars Ready for Pickup
                </h2>
                <Link to="/cars" className="text-xs font-semibold text-blue-400 hover:text-blue-300">
                  Explore full fleet →
                </Link>
              </div>
              <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
                {dashboard.available_cars.slice(0, 3).map((v) => (
                  <VehicleCard
                    key={v.id}
                    vehicle={v}
                    isFavourite={dashboard.favourite_vehicles.some((f) => f.id === v.id)}
                    onToggleFavourite={handleToggleFav}
                  />
                ))}
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  );
}
