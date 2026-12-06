import { useEffect, useState } from "react";
import { Loader2, Sparkles } from "lucide-react";
import Navbar from "../components/Navbar";
import VehicleCard from "../components/VehicleCard";
import { extractApiError } from "../services/api";
import { fetchAiRecommendations } from "../services/aiService";

const PURPOSES = [
  { value: "", label: "Any Trip Purpose" },
  { value: "family_trip", label: "Family Trip" },
  { value: "business", label: "Business Travel" },
  { value: "city_commute", label: "City Commute" },
  { value: "highway_tour", label: "Highway Road Trip" },
  { value: "eco_drive", label: "Eco / Zero Emission" },
  { value: "luxury_event", label: "Luxury & Events" },
];

export default function RecommendationsPage() {
  const [form, setForm] = useState({
    passengers: "4",
    max_budget: "4000",
    purpose: "family_trip",
    fuel_preference: "",
    transmission: "",
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const runRecommend = async (override = null) => {
    const f = override || form;
    setLoading(true);
    setError("");
    try {
      const data = await fetchAiRecommendations({
        passengers: Number(f.passengers || 1),
        max_budget: f.max_budget ? Number(f.max_budget) : null,
        purpose: f.purpose || null,
        fuel_preference: f.fuel_preference || null,
        transmission: f.transmission || null,
        limit: 6,
      });
      setResult(data);
    } catch (err) {
      setError(extractApiError(err, "Unable to compute recommendations."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runRecommend();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const inputClass =
    "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-blue-400">
            <Sparkles className="h-4 w-4" />
            AI Recommendation Engine
          </span>
          <h1 className="mt-1 text-3xl font-bold text-white">Smart Vehicle Finder</h1>
          <p className="mt-1 text-sm text-slate-400">
            Tailored recommendations combining your rental purpose, passenger count, budget, and
            profile preferences.
          </p>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            runRecommend();
          }}
          className="mt-6 grid gap-4 rounded-3xl border border-slate-800 bg-slate-900/80 p-6 sm:grid-cols-2 lg:grid-cols-6"
        >
          <div>
            <label className="text-xs uppercase text-slate-400">Passengers</label>
            <input
              type="number"
              min="1"
              max="12"
              value={form.passengers}
              onChange={(e) => setForm({ ...form, passengers: e.target.value })}
              className={inputClass}
            />
          </div>
          <div>
            <label className="text-xs uppercase text-slate-400">Max Budget (₹/day)</label>
            <input
              type="number"
              min="500"
              value={form.max_budget}
              onChange={(e) => setForm({ ...form, max_budget: e.target.value })}
              className={inputClass}
            />
          </div>
          <div>
            <label className="text-xs uppercase text-slate-400">Rental Purpose</label>
            <select
              value={form.purpose}
              onChange={(e) => setForm({ ...form, purpose: e.target.value })}
              className={inputClass}
            >
              {PURPOSES.map((p) => (
                <option key={p.value} value={p.value}>
                  {p.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs uppercase text-slate-400">Fuel</label>
            <select
              value={form.fuel_preference}
              onChange={(e) => setForm({ ...form, fuel_preference: e.target.value })}
              className={inputClass}
            >
              <option value="">Any Fuel</option>
              {["Petrol", "Diesel", "Electric", "Hybrid"].map((f) => (
                <option key={f} value={f}>
                  {f}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs uppercase text-slate-400">Transmission</label>
            <select
              value={form.transmission}
              onChange={(e) => setForm({ ...form, transmission: e.target.value })}
              className={inputClass}
            >
              <option value="">Any</option>
              <option value="Automatic">Automatic</option>
              <option value="Manual">Manual</option>
            </select>
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              className="w-full rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-500"
            >
              Find Best Cars
            </button>
          </div>
        </form>

        {error && (
          <div className="mt-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            {error}
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center py-24 text-slate-400">
            <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
            Scoring fleet vehicles...
          </div>
        ) : (
          <div className="mt-8 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {result?.recommendations?.map((rec) => (
              <div key={rec.vehicle.id} className="space-y-2.5">
                <VehicleCard vehicle={rec.vehicle} showFavourite={false} />
                <div className="flex flex-wrap items-center gap-1.5 px-1">
                  <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-bold text-emerald-300">
                    {rec.match_score}% Match
                  </span>
                  {rec.match_reasons.slice(0, 2).map((reason) => (
                    <span
                      key={reason}
                      className="rounded-full bg-slate-800 px-2.5 py-0.5 text-[11px] text-slate-300"
                    >
                      {reason}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
