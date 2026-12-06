import { useCallback, useEffect, useState } from "react";
import {
  AlertOctagon,
  Award,
  CloudSun,
  Loader2,
  Star,
} from "lucide-react";
import Navbar from "../components/Navbar";
import { extractApiError } from "../services/api";
import {
  createEmergencyRequest,
  fetchMyEmergencies,
  fetchMyLoyalty,
  fetchWeatherSuggestions,
  submitReview,
} from "../services/advancedService";
import { fetchMyBookings } from "../services/bookingService";

export default function CustomerSupportAndLoyaltyPage() {
  const [loyalty, setLoyalty] = useState(null);
  const [bookings, setBookings] = useState([]);
  const [emergencies, setEmergencies] = useState([]);
  const [weather, setWeather] = useState(null);
  const [city, setCity] = useState("Bengaluru");

  const [emForm, setEmForm] = useState({
    booking_id: "",
    issue_type: "breakdown",
    location_text: "",
    description: "",
  });
  const [revForm, setRevForm] = useState({
    booking_id: "",
    rating: "5",
    title: "",
    comment: "",
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [loy, myBooks, ems, w] = await Promise.all([
        fetchMyLoyalty(),
        fetchMyBookings(),
        fetchMyEmergencies(),
        fetchWeatherSuggestions(city).catch(() => null),
      ]);
      setLoyalty(loy);
      setBookings(myBooks);
      setEmergencies(ems);
      setWeather(w);

      const active = myBooks.find((b) => b.status === "Active");
      const completed = myBooks.find((b) => b.status === "Completed");
      if (active && !emForm.booking_id) {
        setEmForm((p) => ({ ...p, booking_id: String(active.id) }));
      }
      if (completed && !revForm.booking_id) {
        setRevForm((p) => ({ ...p, booking_id: String(completed.id) }));
      }
    } catch (err) {
      setError(extractApiError(err, "Unable to load loyalty and support tools."));
    } finally {
      setLoading(false);
    }
  }, [city, emForm.booking_id, revForm.booking_id]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const activeBookings = bookings.filter((b) => b.status === "Active");
  const completedBookings = bookings.filter((b) => b.status === "Completed");

  const handleEmergencySubmit = async (e) => {
    e.preventDefault();
    setError("");
    setNotice("");
    try {
      await createEmergencyRequest({
        ...emForm,
        booking_id: Number(emForm.booking_id),
      });
      setNotice("Roadside assistance team has been alerted.");
      setEmForm((p) => ({ ...p, location_text: "", description: "" }));
      await loadData();
    } catch (err) {
      setError(extractApiError(err, "Unable to submit emergency request."));
    }
  };

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setNotice("");
    try {
      await submitReview({
        booking_id: Number(revForm.booking_id),
        rating: Number(revForm.rating),
        title: revForm.title || null,
        comment: revForm.comment || null,
      });
      setNotice("Thank you! Your verified review has been published.");
      setRevForm((p) => ({ ...p, title: "", comment: "" }));
    } catch (err) {
      setError(extractApiError(err, "Unable to submit review."));
    }
  };

  const handleWeatherCheck = async (e) => {
    e.preventDefault();
    const w = await fetchWeatherSuggestions(city);
    setWeather(w);
  };

  const inputClass =
    "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white";

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100">
        <Navbar />
        <div className="flex items-center justify-center py-24 text-slate-400">
          <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
          Loading Rewards & Support...
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-7xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
        <h1 className="text-3xl font-bold text-white">Loyalty, Support & Trip Tools</h1>

        {error && (
          <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            {error}
          </div>
        )}
        {notice && (
          <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
            {notice}
          </div>
        )}

        {/* Loyalty & Weather */}
        <div className="grid gap-6 lg:grid-cols-2">
          {loyalty && (
            <section className="rounded-3xl border border-slate-800 bg-gradient-to-br from-slate-900 to-amber-950/20 p-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Award className="h-7 w-7 text-amber-400" />
                  <div>
                    <p className="text-xs uppercase text-amber-300">Membership Tier</p>
                    <h2 className="text-2xl font-extrabold text-white">
                      {loyalty.loyalty_tier} ({loyalty.total_loyalty_points} pts)
                    </h2>
                  </div>
                </div>
                {loyalty.referral_code && (
                  <div className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-right text-xs">
                    <p className="text-slate-400">Referral Code</p>
                    <p className="font-mono font-bold text-blue-400">{loyalty.referral_code}</p>
                  </div>
                )}
              </div>

              <p className="mt-3 text-xs text-slate-300">
                {loyalty.next_tier
                  ? `Earn ${loyalty.points_to_next_tier} more points to unlock ${loyalty.next_tier} tier.`
                  : "You have unlocked our top Platinum membership tier!"}
              </p>

              <div className="mt-4 space-y-2 text-xs">
                <p className="font-semibold uppercase text-slate-400">Recent Points Activity</p>
                {loyalty.transactions.length === 0 ? (
                  <p className="text-slate-500">Complete a rental to start earning points.</p>
                ) : (
                  loyalty.transactions.slice(0, 4).map((t) => (
                    <div
                      key={t.id}
                      className="flex justify-between rounded-xl bg-slate-950/70 px-3 py-2"
                    >
                      <span className="text-slate-300">{t.description || t.transaction_type}</span>
                      <span
                        className={`font-bold ${
                          t.points_change >= 0 ? "text-emerald-400" : "text-rose-400"
                        }`}
                      >
                        {t.points_change >= 0 ? `+${t.points_change}` : t.points_change} pts
                      </span>
                    </div>
                  ))
                )}
              </div>
            </section>
          )}

          <section className="rounded-3xl border border-slate-800 bg-slate-900/70 p-6">
            <h2 className="flex items-center gap-2 text-lg font-bold text-white">
              <CloudSun className="h-5 w-5 text-blue-400" />
              Weather-Aware Trip Suggestions
            </h2>
            <form onSubmit={handleWeatherCheck} className="mt-3 flex gap-2">
              <input
                type="text"
                value={city}
                onChange={(e) => setCity(e.target.value)}
                placeholder="Enter destination city..."
                className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
              <button
                type="submit"
                className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white"
              >
                Check
              </button>
            </form>
            {weather && (
              <div className="mt-4 rounded-2xl border border-slate-800 bg-slate-950/70 p-4 text-sm">
                <p className="font-semibold text-white">
                  {weather.city}{" "}
                  {weather.configured && weather.temperature_c !== null
                    ? `• ${weather.condition} (${weather.temperature_c}°C)`
                    : ""}
                </p>
                <p className="mt-1 text-xs leading-relaxed text-slate-300">{weather.advisory}</p>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {weather.recommended_categories.map((cat) => (
                    <span
                      key={cat}
                      className="rounded-full bg-blue-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-blue-300"
                    >
                      Suggested: {cat}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </section>
        </div>

        {/* Emergency Assistance & Verified Reviews */}
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="rounded-3xl border border-slate-800 bg-slate-900/70 p-6">
            <h2 className="flex items-center gap-2 text-lg font-bold text-white">
              <AlertOctagon className="h-5 w-5 text-rose-400" />
              24/7 Roadside Emergency Assistance
            </h2>
            {activeBookings.length === 0 ? (
              <p className="mt-3 text-xs text-slate-400">
                Available whenever you have an Active rental trip.
              </p>
            ) : (
              <form onSubmit={handleEmergencySubmit} className="mt-4 space-y-3">
                <select
                  value={emForm.booking_id}
                  onChange={(e) => setEmForm({ ...emForm, booking_id: e.target.value })}
                  className={inputClass}
                >
                  {activeBookings.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.booking_code} — {b.vehicle?.brand} {b.vehicle?.model}
                    </option>
                  ))}
                </select>
                <select
                  value={emForm.issue_type}
                  onChange={(e) => setEmForm({ ...emForm, issue_type: e.target.value })}
                  className={inputClass}
                >
                  {["breakdown", "accident", "flat_tire", "battery", "fuel", "other"].map((t) => (
                    <option key={t} value={t}>
                      {t.replace("_", " ")}
                    </option>
                  ))}
                </select>
                <input
                  type="text"
                  required
                  placeholder="Current landmark / highway location"
                  value={emForm.location_text}
                  onChange={(e) => setEmForm({ ...emForm, location_text: e.target.value })}
                  className={inputClass}
                />
                <textarea
                  rows={2}
                  required
                  placeholder="Describe the issue..."
                  value={emForm.description}
                  onChange={(e) => setEmForm({ ...emForm, description: e.target.value })}
                  className={inputClass}
                />
                <button
                  type="submit"
                  className="rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-500"
                >
                  Request Immediate Assistance
                </button>
              </form>
            )}

            {emergencies.length > 0 && (
              <div className="mt-4 space-y-2 text-xs">
                {emergencies.map((em) => (
                  <div key={em.id} className="rounded-xl bg-slate-950 p-3">
                    <span className="font-bold text-rose-300">{em.issue_type}</span> •{" "}
                    <span className="text-white">{em.status}</span> — {em.location_text}
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="rounded-3xl border border-slate-800 bg-slate-900/70 p-6">
            <h2 className="flex items-center gap-2 text-lg font-bold text-white">
              <Star className="h-5 w-5 text-amber-400" />
              Rate & Review a Completed Trip
            </h2>
            {completedBookings.length === 0 ? (
              <p className="mt-3 text-xs text-slate-400">
                Complete a rental to unlock verified vehicle reviews.
              </p>
            ) : (
              <form onSubmit={handleReviewSubmit} className="mt-4 space-y-3">
                <select
                  value={revForm.booking_id}
                  onChange={(e) => setRevForm({ ...revForm, booking_id: e.target.value })}
                  className={inputClass}
                >
                  {completedBookings.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.booking_code} — {b.vehicle?.brand} {b.vehicle?.model}
                    </option>
                  ))}
                </select>
                <select
                  value={revForm.rating}
                  onChange={(e) => setRevForm({ ...revForm, rating: e.target.value })}
                  className={inputClass}
                >
                  {[5, 4, 3, 2, 1].map((r) => (
                    <option key={r} value={r}>
                      {r} Star{r > 1 ? "s" : ""}
                    </option>
                  ))}
                </select>
                <input
                  type="text"
                  placeholder="Review headline"
                  value={revForm.title}
                  onChange={(e) => setRevForm({ ...revForm, title: e.target.value })}
                  className={inputClass}
                />
                <textarea
                  rows={2}
                  placeholder="Share your driving experience..."
                  value={revForm.comment}
                  onChange={(e) => setRevForm({ ...revForm, comment: e.target.value })}
                  className={inputClass}
                />
                <button
                  type="submit"
                  className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500"
                >
                  Publish Verified Review
                </button>
              </form>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}
