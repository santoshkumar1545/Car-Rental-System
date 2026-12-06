import { useEffect, useState } from "react";
import { AlertTriangle, Calculator, Fuel, Info, Loader2, Navigation } from "lucide-react";
import Navbar from "../components/Navbar";
import { extractApiError } from "../services/api";
import { calculateTripCost } from "../services/pricingService";
import { fetchLocations, fetchVehicles } from "../services/vehicleService";

export default function TripCalculatorPage() {
  const [vehicles, setVehicles] = useState([]);
  const [locations, setLocations] = useState([]);
  const [selectedVehicleId, setSelectedVehicleId] = useState("");
  const [useHubDistance, setUseHubDistance] = useState(false);

  const [form, setForm] = useState({
    starting_location: "Bengaluru",
    destination: "Mysuru",
    starting_location_id: "",
    destination_location_id: "",
    estimated_distance_km: "300",
    rental_days: "3",
    fuel_type: "Petrol",
    expected_mileage_kmpl: "18",
    daily_rate: "2400",
    security_deposit: "5000",
    insurance_selected: true,
    additional_service_charges: "0",
  });

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      fetchVehicles({ page_size: 50 }).catch(() => ({ items: [] })),
      fetchLocations().catch(() => []),
    ]).then(([carsPage, locs]) => {
      setVehicles(carsPage.items || []);
      setLocations(locs);
      if (locs.length >= 2) {
        setForm((p) => ({
          ...p,
          starting_location_id: String(locs[0].id),
          destination_location_id: String(locs[locs.length - 1].id),
        }));
      }
    });
  }, []);

  const handleVehicleSelect = (vid) => {
    setSelectedVehicleId(vid);
    const car = vehicles.find((v) => v.id === Number(vid));
    if (car) {
      setForm((p) => ({
        ...p,
        fuel_type: car.fuel_type,
        expected_mileage_kmpl: String(car.mileage_kmpl),
        daily_rate: String(car.daily_rate),
        security_deposit: String(car.security_deposit),
      }));
    }
  };

  const handleCalculate = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const startHub = locations.find((l) => l.id === Number(form.starting_location_id));
      const destHub = locations.find((l) => l.id === Number(form.destination_location_id));
      const payload = {
        vehicle_id: selectedVehicleId ? Number(selectedVehicleId) : null,
        starting_location: useHubDistance && startHub ? startHub.name : form.starting_location,
        destination: useHubDistance && destHub ? destHub.name : form.destination,
        starting_location_id: useHubDistance ? Number(form.starting_location_id) : null,
        destination_location_id: useHubDistance ? Number(form.destination_location_id) : null,
        estimated_distance_km: useHubDistance ? null : Number(form.estimated_distance_km),
        rental_days: Number(form.rental_days),
        fuel_type: form.fuel_type,
        expected_mileage_kmpl: Number(form.expected_mileage_kmpl),
        daily_rate: Number(form.daily_rate),
        security_deposit: Number(form.security_deposit),
        insurance_selected: form.insurance_selected,
        additional_service_charges: Number(form.additional_service_charges || 0),
      };
      const estimate = await calculateTripCost(payload);
      setResult(estimate);
    } catch (err) {
      setError(extractApiError(err, "Unable to calculate trip estimate."));
    } finally {
      setLoading(false);
    }
  };

  const inputClass =
    "mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white focus:border-blue-500 focus:outline-none";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-blue-400">
            <Calculator className="h-4 w-4" />
            Smart Trip Cost Calculator
          </span>
          <h1 className="mt-1 text-3xl font-bold text-white">Plan Your Total Trip Budget</h1>
          <p className="mt-1 text-sm text-slate-400">
            Estimate rental, fuel/charging, insurance, taxes, and security deposit before booking.
          </p>
        </div>

        <div className="mt-8 grid gap-8 lg:grid-cols-12">
          <form
            onSubmit={handleCalculate}
            className="space-y-5 rounded-3xl border border-slate-800 bg-slate-900/80 p-6 sm:p-8 lg:col-span-7"
          >
            {error && (
              <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
                {error}
              </div>
            )}

            <div>
              <label className="text-xs font-semibold uppercase text-slate-400">
                Pre-fill from DriveEase Fleet (Optional)
              </label>
              <select
                value={selectedVehicleId}
                onChange={(e) => handleVehicleSelect(e.target.value)}
                className={inputClass}
              >
                <option value="">Custom Vehicle Specs</option>
                {vehicles.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.brand} {v.model} ({v.fuel_type} • ₹{Number(v.daily_rate)}/day)
                  </option>
                ))}
              </select>
            </div>

            <label className="flex items-center gap-2 text-xs font-medium text-blue-300">
              <input
                type="checkbox"
                checked={useHubDistance}
                onChange={(e) => setUseHubDistance(e.target.checked)}
                className="h-4 w-4 rounded border-slate-600"
              />
              Auto-calculate inter-hub distance using Geopy coordinates
            </label>

            {useHubDistance ? (
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="text-xs font-semibold uppercase text-slate-400">
                    Starting Hub
                  </label>
                  <select
                    value={form.starting_location_id}
                    onChange={(e) => setForm({ ...form, starting_location_id: e.target.value })}
                    className={inputClass}
                  >
                    {locations.map((loc) => (
                      <option key={loc.id} value={loc.id}>
                        {loc.city} — {loc.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="text-xs font-semibold uppercase text-slate-400">
                    Destination Hub
                  </label>
                  <select
                    value={form.destination_location_id}
                    onChange={(e) =>
                      setForm({ ...form, destination_location_id: e.target.value })
                    }
                    className={inputClass}
                  >
                    {locations.map((loc) => (
                      <option key={loc.id} value={loc.id}>
                        {loc.city} — {loc.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            ) : (
              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label className="text-xs font-semibold uppercase text-slate-400">
                    Starting Location *
                  </label>
                  <input
                    type="text"
                    required
                    value={form.starting_location}
                    onChange={(e) => setForm({ ...form, starting_location: e.target.value })}
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold uppercase text-slate-400">
                    Destination *
                  </label>
                  <input
                    type="text"
                    required
                    value={form.destination}
                    onChange={(e) => setForm({ ...form, destination: e.target.value })}
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold uppercase text-slate-400">
                    Est. Distance (km) *
                  </label>
                  <input
                    type="number"
                    min="1"
                    required
                    value={form.estimated_distance_km}
                    onChange={(e) => setForm({ ...form, estimated_distance_km: e.target.value })}
                    className={inputClass}
                  />
                </div>
              </div>
            )}

            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Rental Days *
                </label>
                <input
                  type="number"
                  min="1"
                  max="90"
                  required
                  value={form.rental_days}
                  onChange={(e) => setForm({ ...form, rental_days: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Fuel Type *
                </label>
                <select
                  value={form.fuel_type}
                  onChange={(e) => setForm({ ...form, fuel_type: e.target.value })}
                  className={inputClass}
                >
                  {["Petrol", "Diesel", "Electric", "Hybrid"].map((f) => (
                    <option key={f} value={f}>
                      {f}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Expected Mileage *
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="1"
                  required
                  value={form.expected_mileage_kmpl}
                  onChange={(e) => setForm({ ...form, expected_mileage_kmpl: e.target.value })}
                  className={inputClass}
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Daily Rate (₹)
                </label>
                <input
                  type="number"
                  min="100"
                  required
                  value={form.daily_rate}
                  onChange={(e) => setForm({ ...form, daily_rate: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Security Deposit (₹)
                </label>
                <input
                  type="number"
                  min="0"
                  value={form.security_deposit}
                  onChange={(e) => setForm({ ...form, security_deposit: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Extra Charges (Tolls/Add-ons)
                </label>
                <input
                  type="number"
                  min="0"
                  value={form.additional_service_charges}
                  onChange={(e) =>
                    setForm({ ...form, additional_service_charges: e.target.value })
                  }
                  className={inputClass}
                />
              </div>
            </div>

            <label className="flex items-center gap-2.5 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={form.insurance_selected}
                onChange={(e) => setForm({ ...form, insurance_selected: e.target.checked })}
                className="h-4 w-4 rounded border-slate-600"
              />
              Include optional trip protection insurance (₹299/day)
            </label>

            <button
              type="submit"
              disabled={loading}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:opacity-60"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Navigation className="h-4 w-4" />}
              <span>Calculate Complete Trip Cost</span>
            </button>
          </form>

          <aside className="lg:col-span-5">
            {!result ? (
              <div className="rounded-3xl border border-dashed border-slate-800 bg-slate-900/40 p-10 text-center text-sm text-slate-400">
                <Fuel className="mx-auto mb-3 h-10 w-10 text-slate-600" />
                Enter your route and vehicle details to view a separated breakdown of guaranteed
                rental fees and estimated fuel costs.
              </div>
            ) : (
              <div className="space-y-4 rounded-3xl border border-slate-800 bg-slate-900/80 p-6">
                <div className="flex items-start gap-2.5 rounded-2xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-amber-200">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                  <span>{result.disclaimer}</span>
                </div>

                <div className="rounded-2xl border border-slate-800 bg-slate-950/70 p-4 text-sm">
                  <p className="text-xs font-semibold uppercase text-slate-400">Route Summary</p>
                  <p className="mt-1 font-semibold text-white">
                    {result.starting_location} → {result.destination}
                  </p>
                  <p className="text-xs text-slate-400">
                    Distance: {Number(result.estimated_distance_km)} km ({result.distance_source.replaceAll("_", " ")}) •{" "}
                    {result.rental_days} days
                  </p>
                </div>

                <div className="space-y-2 text-sm">
                  <p className="text-xs font-bold uppercase tracking-wider text-blue-400">
                    Fixed / Policy Charges
                  </p>
                  <div className="flex justify-between text-slate-300">
                    <span>Rental Charges</span>
                    <span>₹{Number(result.rental_charges).toLocaleString("en-IN")}</span>
                  </div>
                  <div className="flex justify-between text-slate-300">
                    <span>Optional Insurance</span>
                    <span>₹{Number(result.insurance_charges).toLocaleString("en-IN")}</span>
                  </div>
                  <div className="flex justify-between text-slate-300">
                    <span>Platform & Extra Services</span>
                    <span>
                      ₹
                      {(
                        Number(result.platform_service_fee) +
                        Number(result.additional_service_charges)
                      ).toLocaleString("en-IN")}
                    </span>
                  </div>
                  <div className="flex justify-between text-slate-300">
                    <span>GST (18%)</span>
                    <span>₹{Number(result.taxes).toLocaleString("en-IN")}</span>
                  </div>

                  <p className="pt-3 text-xs font-bold uppercase tracking-wider text-amber-300">
                    Estimated Fuel Expense
                  </p>
                  <div className="flex justify-between text-amber-200">
                    <span>
                      Est. {result.fuel_type} ({Number(result.estimated_fuel_units)} units @ ₹
                      {Number(result.fuel_unit_price)})
                    </span>
                    <span>₹{Number(result.estimated_fuel_expenses).toLocaleString("en-IN")}</span>
                  </div>

                  <div className="border-t border-slate-800 pt-3">
                    <div className="flex justify-between text-base font-bold text-white">
                      <span>Est. Trip Cost (excl. Deposit)</span>
                      <span>
                        ₹{Number(result.estimated_trip_cost_excl_deposit).toLocaleString("en-IN")}
                      </span>
                    </div>
                    <div className="mt-1 flex justify-between text-xs text-slate-400">
                      <span className="flex items-center gap-1">
                        <Info className="h-3.5 w-3.5" /> Refundable Security Deposit
                      </span>
                      <span>₹{Number(result.security_deposit).toLocaleString("en-IN")}</span>
                    </div>
                    <div className="mt-2 flex justify-between text-sm font-semibold text-blue-300">
                      <span>Total Outlay incl. Deposit</span>
                      <span>
                        ₹{Number(result.estimated_total_with_deposit).toLocaleString("en-IN")}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </aside>
        </div>
      </main>
    </div>
  );
}
