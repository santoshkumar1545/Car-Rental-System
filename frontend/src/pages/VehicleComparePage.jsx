import { useEffect, useState } from "react";
import { Award, CheckCircle2, Loader2, Plus, Scale, Star, Trophy, X } from "lucide-react";
import { Link } from "react-router-dom";
import Navbar from "../components/Navbar";
import { useComparison } from "../context/ComparisonContext";
import { extractApiError } from "../services/api";
import { compareVehicles, fetchVehicles } from "../services/vehicleService";

const PRIORITIES = [
  { value: "balanced", label: "Balanced Value" },
  { value: "lowest_price", label: "Lowest Price" },
  { value: "best_mileage", label: "Best Mileage" },
  { value: "highest_rating", label: "Highest Rated" },
  { value: "most_spacious", label: "Most Spacious" },
];

export default function VehicleComparePage() {
  const { compareItems, toggleCompare, removeCompare } = useComparison();
  const [priority, setPriority] = useState("balanced");
  const [comparison, setComparison] = useState(null);
  const [allVehicles, setAllVehicles] = useState([]);
  const [selectedToAdd, setSelectedToAdd] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchVehicles({ page_size: 50 })
      .then((res) => setAllVehicles(res.items || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (compareItems.length < 2) {
      setComparison(null);
      return;
    }
    setLoading(true);
    setError("");
    compareVehicles(
      compareItems.map((c) => c.id),
      priority
    )
      .then(setComparison)
      .catch((err) => setError(extractApiError(err, "Unable to compare vehicles.")))
      .finally(() => setLoading(false));
  }, [compareItems, priority]);

  const handleAddVehicle = () => {
    if (!selectedToAdd) return;
    const found = allVehicles.find((v) => v.id === Number(selectedToAdd));
    if (found) {
      toggleCompare(found);
      setSelectedToAdd("");
    }
  };

  const availableChoices = allVehicles.filter(
    (v) => !compareItems.some((selected) => selected.id === v.id)
  );

  const recommendedCar = comparison?.vehicles?.find(
    (v) => v.id === comparison.recommended_vehicle_id
  );

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-blue-400">
              <Scale className="h-4 w-4" />
              Smart Comparison Engine
            </span>
            <h1 className="mt-1 text-3xl font-bold text-white">Compare Up to 3 Vehicles</h1>
            <p className="mt-1 text-sm text-slate-400">
              Choose your top priority and highlight the best option across specs, efficiency, and
              price.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {compareItems.length < 3 && availableChoices.length > 0 && (
              <div className="flex items-center gap-2">
                <select
                  value={selectedToAdd}
                  onChange={(e) => setSelectedToAdd(e.target.value)}
                  className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
                >
                  <option value="">Add car to compare...</option>
                  {availableChoices.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.brand} {v.model} (₹{Number(v.daily_rate)}/day)
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  onClick={handleAddVehicle}
                  className="inline-flex items-center gap-1 rounded-xl bg-slate-800 px-3 py-2 text-sm font-medium text-white hover:bg-slate-700"
                >
                  <Plus className="h-4 w-4" />
                  Add
                </button>
              </div>
            )}

            <select
              value={priority}
              onChange={(e) => setPriority(e.target.value)}
              aria-label="Comparison priority"
              className="rounded-xl border border-blue-500/40 bg-slate-900 px-3.5 py-2 text-sm font-medium text-white focus:outline-none"
            >
              {PRIORITIES.map((p) => (
                <option key={p.value} value={p.value}>
                  Priority: {p.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        {error && (
          <div className="mt-6 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            {error}
          </div>
        )}

        {compareItems.length < 2 ? (
          <div className="mt-10 rounded-3xl border border-dashed border-slate-800 bg-slate-900/40 p-14 text-center">
            <Scale className="mx-auto h-12 w-12 text-slate-600" />
            <h2 className="mt-4 text-lg font-semibold text-white">
              Select at least 2 vehicles to compare
            </h2>
            <p className="mt-1 text-sm text-slate-400">
              Currently selected: {compareItems.length}/3. Pick another vehicle above or browse the
              fleet.
            </p>
            <Link
              to="/cars"
              className="mt-5 inline-flex rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-500"
            >
              Browse Fleet
            </Link>
          </div>
        ) : loading ? (
          <div className="flex items-center justify-center py-24 text-slate-400">
            <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
            Computing comparison...
          </div>
        ) : (
          comparison && (
            <div className="mt-8 space-y-6">
              {recommendedCar && (
                <div className="flex flex-col gap-3 rounded-2xl border border-emerald-500/40 bg-emerald-500/10 p-5 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex items-start gap-3">
                    <Trophy className="mt-0.5 h-6 w-6 shrink-0 text-emerald-400" />
                    <div>
                      <p className="text-xs font-bold uppercase tracking-wider text-emerald-300">
                        Best Pick for {PRIORITIES.find((p) => p.value === priority)?.label}
                      </p>
                      <p className="text-lg font-bold text-white">
                        {recommendedCar.brand} {recommendedCar.model}
                      </p>
                      <p className="text-sm text-slate-200">{comparison.recommendation_reason}</p>
                    </div>
                  </div>
                  <Link
                    to={`/cars/${recommendedCar.id}`}
                    className="rounded-xl bg-emerald-500 px-4 py-2 text-center text-xs font-bold text-slate-950 hover:bg-emerald-400"
                  >
                    View Best Option
                  </Link>
                </div>
              )}

              <div className="overflow-x-auto rounded-3xl border border-slate-800 bg-slate-900/70">
                <table className="w-full min-w-[680px] text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-800 bg-slate-950/70">
                      <th className="w-48 px-5 py-4 text-xs font-semibold uppercase tracking-wider text-slate-400">
                        Specification
                      </th>
                      {comparison.vehicles.map((v) => {
                        const isBest = v.id === comparison.recommended_vehicle_id;
                        return (
                          <th
                            key={v.id}
                            className={`px-5 py-4 align-top ${
                              isBest ? "bg-emerald-500/5" : ""
                            }`}
                          >
                            <div className="flex items-start justify-between gap-2">
                              <div>
                                {isBest && (
                                  <span className="mb-1.5 inline-flex items-center gap-1 rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-[10px] font-bold uppercase text-emerald-300">
                                    <Award className="h-3 w-3" /> Best Option
                                  </span>
                                )}
                                <Link
                                  to={`/cars/${v.id}`}
                                  className="block text-base font-bold text-white hover:text-blue-400"
                                >
                                  {v.brand} {v.model}
                                </Link>
                                <span className="text-xs font-normal text-slate-400">
                                  {v.category?.name} • {v.manufacturing_year}
                                </span>
                              </div>
                              <button
                                type="button"
                                onClick={() => removeCompare(v.id)}
                                className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-rose-300"
                                title="Remove from comparison"
                              >
                                <X className="h-4 w-4" />
                              </button>
                            </div>
                          </th>
                        );
                      })}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    <tr>
                      <td className="px-5 py-4 font-medium text-slate-400">Daily Rental Price</td>
                      {comparison.vehicles.map((v) => (
                        <td key={v.id} className="px-5 py-4 font-bold text-white">
                          ₹{Number(v.daily_rate).toLocaleString("en-IN")}/day
                          {comparison.metric_winners.lowest_price === v.id && (
                            <span className="ml-2 rounded bg-blue-500/20 px-1.5 py-0.5 text-[10px] text-blue-300">
                              Lowest
                            </span>
                          )}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="px-5 py-4 font-medium text-slate-400">Mileage</td>
                      {comparison.vehicles.map((v) => (
                        <td key={v.id} className="px-5 py-4 text-slate-200">
                          {Number(v.mileage_kmpl)}{" "}
                          {v.fuel_type === "Electric" ? "km/kWh" : "km/l"}
                          {comparison.metric_winners.best_mileage === v.id && (
                            <span className="ml-2 rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] text-emerald-300">
                              Best
                            </span>
                          )}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="px-5 py-4 font-medium text-slate-400">Fuel Type</td>
                      {comparison.vehicles.map((v) => (
                        <td key={v.id} className="px-5 py-4 text-slate-200">
                          {v.fuel_type}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="px-5 py-4 font-medium text-slate-400">Transmission</td>
                      {comparison.vehicles.map((v) => (
                        <td key={v.id} className="px-5 py-4 text-slate-200">
                          {v.transmission}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="px-5 py-4 font-medium text-slate-400">Seating Capacity</td>
                      {comparison.vehicles.map((v) => (
                        <td key={v.id} className="px-5 py-4 text-slate-200">
                          {v.seating_capacity} Seats
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="px-5 py-4 font-medium text-slate-400">Boot Space</td>
                      {comparison.vehicles.map((v) => (
                        <td key={v.id} className="px-5 py-4 text-slate-200">
                          {v.boot_space_liters ? `${v.boot_space_liters} L` : "—"}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="px-5 py-4 font-medium text-slate-400">Customer Rating</td>
                      {comparison.vehicles.map((v) => (
                        <td key={v.id} className="px-5 py-4 text-amber-300">
                          <span className="inline-flex items-center gap-1 font-semibold">
                            <Star className="h-4 w-4 fill-amber-400 text-amber-400" />
                            {Number(v.average_rating || 0).toFixed(1)} ({v.total_reviews})
                          </span>
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="px-5 py-4 align-top font-medium text-slate-400">Features</td>
                      {comparison.vehicles.map((v) => {
                        const feats = Object.entries(v.features_json || {}).filter(([, val]) =>
                          Boolean(val)
                        );
                        return (
                          <td key={v.id} className="px-5 py-4">
                            <div className="flex flex-wrap gap-1.5">
                              {feats.length === 0 ? (
                                <span className="text-slate-500">Standard</span>
                              ) : (
                                feats.map(([f]) => (
                                  <span
                                    key={f}
                                    className="inline-flex items-center gap-1 rounded-full bg-slate-950 px-2.5 py-0.5 text-xs text-slate-300"
                                  >
                                    <CheckCircle2 className="h-3 w-3 text-emerald-400" />
                                    {f.replaceAll("_", " ")}
                                  </span>
                                ))
                              )}
                            </div>
                          </td>
                        );
                      })}
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          )
        )}
      </main>
    </div>
  );
}
