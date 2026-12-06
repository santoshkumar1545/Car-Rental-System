import { useEffect, useMemo, useState } from "react";
import { ArrowLeft, CalendarCheck, CheckCircle2, FileUp, Loader2, Shield } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import AvailabilityCalendar from "../components/AvailabilityCalendar";
import Navbar from "../components/Navbar";
import { useAuth } from "../context/AuthContext";
import { extractApiError } from "../services/api";
import { uploadDrivingLicence } from "../services/authService";
import { createBooking, fetchVehicleAvailability } from "../services/bookingService";
import { fetchDynamicQuote } from "../services/pricingService";
import { fetchLocations, fetchVehicleById } from "../services/vehicleService";

export default function BookingPage() {
  const { vehicleId } = useParams();
  const navigate = useNavigate();
  const { user, profile } = useAuth();

  const [vehicle, setVehicle] = useState(null);
  const [locations, setLocations] = useState([]);
  const [availability, setAvailability] = useState({ blocked_dates: [] });
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");

  const defaultPickup = new Date(Date.now() + 24 * 3600 * 1000).toISOString().slice(0, 16);
  const defaultReturn = new Date(Date.now() + 72 * 3600 * 1000).toISOString().slice(0, 16);

  const [form, setForm] = useState({
    pickup_location_id: "",
    return_location_id: "",
    pickup_datetime: defaultPickup,
    return_datetime: defaultReturn,
    driver_name: user?.full_name || "",
    driver_phone: user?.phone_number || "",
    driver_licence_number: profile?.driving_licence_number || "",
    driver_licence_doc_url: profile?.driving_licence_doc_url || "",
    insurance_selected: true,
    coupon_code: "",
    loyalty_points_to_redeem: 0,
    notes: "",
  });

  useEffect(() => {
    Promise.all([
      fetchVehicleById(vehicleId),
      fetchLocations(),
      fetchVehicleAvailability(vehicleId),
    ])
      .then(([car, locs, avail]) => {
        setVehicle(car);
        setLocations(locs);
        setAvailability(avail || { blocked_dates: [] });
        const defaultHubId = car?.location?.id || locs?.[0]?.id || "";
        setForm((prev) => ({
          ...prev,
          pickup_location_id: String(defaultHubId),
          return_location_id: String(defaultHubId),
          driver_name: prev.driver_name || user?.full_name || "",
          driver_phone: prev.driver_phone || user?.phone_number || "",
          driver_licence_number:
            prev.driver_licence_number || profile?.driving_licence_number || "",
          driver_licence_doc_url:
            prev.driver_licence_doc_url || profile?.driving_licence_doc_url || "",
        }));
      })
      .catch((err) => setError(extractApiError(err, "Unable to initialize booking form.")))
      .finally(() => setLoading(false));
  }, [vehicleId, user, profile]);

  const [quote, setQuote] = useState(null);

  useEffect(() => {
    if (!vehicle || !form.pickup_datetime || !form.return_datetime) return;
    const start = new Date(form.pickup_datetime);
    const end = new Date(form.return_datetime);
    if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime()) || end <= start) {
      setQuote(null);
      return;
    }

    fetchDynamicQuote({
      vehicle_id: Number(vehicleId),
      pickup_datetime: start.toISOString(),
      return_datetime: end.toISOString(),
      insurance_selected: form.insurance_selected,
      coupon_code: form.coupon_code.trim() || null,
      loyalty_points_to_redeem: Number(form.loyalty_points_to_redeem || 0),
    })
      .then(setQuote)
      .catch(() => {});
  }, [
    vehicle,
    vehicleId,
    form.pickup_datetime,
    form.return_datetime,
    form.insurance_selected,
    form.coupon_code,
    form.loyalty_points_to_redeem,
  ]);

  const estimate = useMemo(() => {
    if (quote) {
      return {
        days: quote.rental_days,
        base: Number(quote.base_rental_amount),
        dynamicAdjustment: Number(quote.dynamic_pricing_adjustment),
        appliedRules: quote.applied_rules || [],
        insurance: Number(quote.insurance_amount),
        serviceFee: Number(quote.service_fee),
        couponDiscount: Number(quote.coupon_discount),
        loyaltyDiscount: Number(quote.loyalty_discount),
        tax: Number(quote.tax_amount),
        deposit: Number(quote.security_deposit),
        total: Number(quote.total_payable),
      };
    }
    if (!vehicle || !form.pickup_datetime || !form.return_datetime) return null;
    const start = new Date(form.pickup_datetime);
    const end = new Date(form.return_datetime);
    if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime()) || end <= start) return null;

    const days = Math.max(1, Math.ceil((end - start) / (1000 * 3600 * 24)));
    const base = Number(vehicle.daily_rate) * days;
    const insurance = form.insurance_selected ? 299 * days : 0;
    const serviceFee = 199;
    const loyaltyDiscount = Math.min(Number(form.loyalty_points_to_redeem || 0), base);
    const taxable = Math.max(0, base + insurance + serviceFee - loyaltyDiscount);
    const tax = Math.round(taxable * 0.18 * 100) / 100;
    const deposit = Number(vehicle.security_deposit || 0);
    return {
      days,
      base,
      dynamicAdjustment: 0,
      appliedRules: [],
      insurance,
      serviceFee,
      couponDiscount: 0,
      loyaltyDiscount,
      tax,
      deposit,
      total: taxable + tax + deposit,
    };
  }, [quote, vehicle, form]);

  const handleLicenceUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError("");
    try {
      const res = await uploadDrivingLicence(file);
      setForm((p) => ({
        ...p,
        driver_licence_doc_url: res.data?.driving_licence_doc_url || "",
      }));
    } catch (err) {
      setError(extractApiError(err, "Failed to upload driving licence."));
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const created = await createBooking({
        vehicle_id: Number(vehicleId),
        pickup_location_id: Number(form.pickup_location_id),
        return_location_id: Number(form.return_location_id),
        pickup_datetime: new Date(form.pickup_datetime).toISOString(),
        return_datetime: new Date(form.return_datetime).toISOString(),
        driver_name: form.driver_name,
        driver_phone: form.driver_phone,
        driver_licence_number: form.driver_licence_number,
        driver_licence_doc_url: form.driver_licence_doc_url || null,
        insurance_selected: form.insurance_selected,
        coupon_code: form.coupon_code.trim() || null,
        loyalty_points_to_redeem: Number(form.loyalty_points_to_redeem || 0),
        notes: form.notes.trim() || null,
      });
      navigate(`/bookings/${created.id}/pay`, { replace: true });
    } catch (err) {
      setError(extractApiError(err, "Unable to complete booking."));
    } finally {
      setSubmitting(false);
    }
  };

  const inputClass =
    "mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white focus:border-blue-500 focus:outline-none";

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100">
        <Navbar />
        <div className="flex items-center justify-center py-24 text-slate-400">
          <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
          Preparing booking checkout...
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <Link
          to={`/cars/${vehicleId}`}
          className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to {vehicle?.brand} {vehicle?.model}
        </Link>

        <h1 className="mt-4 text-3xl font-bold text-white">Reserve Your Vehicle</h1>

        {error && (
          <div className="mt-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            {error}
          </div>
        )}

        <div className="mt-8 grid gap-8 lg:grid-cols-12">
          <form
            onSubmit={handleSubmit}
            className="space-y-6 rounded-3xl border border-slate-800 bg-slate-900/80 p-6 sm:p-8 lg:col-span-7"
          >
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Pickup Hub *
                </label>
                <select
                  value={form.pickup_location_id}
                  onChange={(e) => {
                    const val = e.target.value;
                    setForm((p) => ({
                      ...p,
                      pickup_location_id: val,
                      return_location_id: vehicle?.allows_multi_location_return
                        ? p.return_location_id
                        : val,
                    }));
                  }}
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
                  Return Hub *
                </label>
                <select
                  value={form.return_location_id}
                  disabled={!vehicle?.allows_multi_location_return}
                  onChange={(e) => setForm({ ...form, return_location_id: e.target.value })}
                  className={`${inputClass} disabled:opacity-60`}
                >
                  {locations.map((loc) => (
                    <option key={loc.id} value={loc.id}>
                      {loc.city} — {loc.name}
                    </option>
                  ))}
                </select>
                {!vehicle?.allows_multi_location_return && (
                  <p className="mt-1 text-[11px] text-slate-400">
                    Same-hub return required for this vehicle.
                  </p>
                )}
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Pickup Date & Time *
                </label>
                <input
                  type="datetime-local"
                  required
                  value={form.pickup_datetime}
                  onChange={(e) => setForm({ ...form, pickup_datetime: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Return Date & Time *
                </label>
                <input
                  type="datetime-local"
                  required
                  value={form.return_datetime}
                  onChange={(e) => setForm({ ...form, return_datetime: e.target.value })}
                  className={inputClass}
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Driver Name *
                </label>
                <input
                  type="text"
                  required
                  value={form.driver_name}
                  onChange={(e) => setForm({ ...form, driver_name: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Driver Phone *
                </label>
                <input
                  type="tel"
                  required
                  value={form.driver_phone}
                  onChange={(e) => setForm({ ...form, driver_phone: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Licence Number *
                </label>
                <input
                  type="text"
                  required
                  value={form.driver_licence_number}
                  onChange={(e) => setForm({ ...form, driver_licence_number: e.target.value })}
                  className={inputClass}
                />
              </div>
            </div>

            <div className="flex flex-col gap-2 rounded-2xl border border-slate-800 bg-slate-950/60 p-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-sm font-medium text-white">Driving Licence Verification Copy</p>
                <p className="text-xs text-slate-400">
                  {form.driver_licence_doc_url
                    ? `Attached: ${form.driver_licence_doc_url}`
                    : "Optional if already uploaded in your profile."}
                </p>
              </div>
              <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:border-blue-500">
                {uploading ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <FileUp className="h-4 w-4" />
                )}
                <span>Upload Licence</span>
                <input
                  type="file"
                  accept=".jpg,.jpeg,.png,.pdf"
                  onChange={handleLicenceUpload}
                  className="hidden"
                />
              </label>
            </div>

            <label className="flex items-start gap-3 rounded-2xl border border-slate-800 bg-slate-950/60 p-4">
              <input
                type="checkbox"
                checked={form.insurance_selected}
                onChange={(e) => setForm({ ...form, insurance_selected: e.target.checked })}
                className="mt-1 h-4 w-4 rounded border-slate-600 text-blue-600"
              />
              <div>
                <span className="flex items-center gap-1.5 text-sm font-semibold text-white">
                  <Shield className="h-4 w-4 text-emerald-400" />
                  Zero-Depreciation Trip Protection (+₹299/day)
                </span>
                <p className="mt-0.5 text-xs text-slate-400">
                  Covers accidental exterior damage and 24/7 priority roadside assistance.
                </p>
              </div>
            </label>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Promo Coupon Code
                </label>
                <input
                  type="text"
                  placeholder="e.g. WELCOME10"
                  value={form.coupon_code}
                  onChange={(e) => setForm({ ...form, coupon_code: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Redeem Loyalty Points (Avail: {profile?.total_loyalty_points ?? 0})
                </label>
                <input
                  type="number"
                  min="0"
                  max={profile?.total_loyalty_points ?? 0}
                  value={form.loyalty_points_to_redeem}
                  onChange={(e) =>
                    setForm({ ...form, loyalty_points_to_redeem: e.target.value })
                  }
                  className={inputClass}
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-5 py-3.5 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:opacity-60"
            >
              {submitting ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <CalendarCheck className="h-4 w-4" />
              )}
              <span>{submitting ? "Creating Reservation..." : "Confirm Reservation"}</span>
            </button>
          </form>

          <aside className="space-y-6 lg:col-span-5">
            <AvailabilityCalendar blockedDates={availability.blocked_dates} />

            {estimate && (
              <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-6">
                <h2 className="text-lg font-bold text-white">Price Breakdown ({estimate.days}d)</h2>
                <div className="mt-4 space-y-2.5 text-sm">
                  <div className="flex justify-between text-slate-300">
                    <span>
                      Base Rental ({estimate.days} × ₹{Number(vehicle.daily_rate).toLocaleString("en-IN")})
                    </span>
                    <span>₹{estimate.base.toLocaleString("en-IN")}</span>
                  </div>
                  {estimate.appliedRules?.map((rule) => (
                    <div
                      key={rule.rule_name}
                      className={`flex justify-between text-xs ${
                        Number(rule.impact_amount) < 0 ? "text-emerald-300" : "text-amber-300"
                      }`}
                    >
                      <span>
                        {rule.rule_name} ({rule.explanation})
                      </span>
                      <span>
                        {Number(rule.impact_amount) >= 0 ? "+" : ""}₹
                        {Number(rule.impact_amount).toLocaleString("en-IN")}
                      </span>
                    </div>
                  ))}
                  {estimate.couponDiscount > 0 && (
                    <div className="flex justify-between text-emerald-300">
                      <span>Coupon Discount</span>
                      <span>-₹{estimate.couponDiscount.toLocaleString("en-IN")}</span>
                    </div>
                  )}
                  <div className="flex justify-between text-slate-300">
                    <span>Trip Insurance</span>
                    <span>₹{estimate.insurance.toLocaleString("en-IN")}</span>
                  </div>
                  <div className="flex justify-between text-slate-300">
                    <span>Platform Service Fee</span>
                    <span>₹{estimate.serviceFee.toLocaleString("en-IN")}</span>
                  </div>
                  {estimate.loyaltyDiscount > 0 && (
                    <div className="flex justify-between text-emerald-300">
                      <span>Loyalty Points Discount</span>
                      <span>-₹{estimate.loyaltyDiscount.toLocaleString("en-IN")}</span>
                    </div>
                  )}
                  <div className="flex justify-between text-slate-300">
                    <span>GST (18%)</span>
                    <span>₹{estimate.tax.toLocaleString("en-IN")}</span>
                  </div>
                  <div className="flex justify-between text-slate-300">
                    <span>Refundable Security Deposit</span>
                    <span>₹{estimate.deposit.toLocaleString("en-IN")}</span>
                  </div>
                  <div className="flex justify-between border-t border-slate-800 pt-3 text-base font-extrabold text-white">
                    <span>Total Payable</span>
                    <span>₹{estimate.total.toLocaleString("en-IN")}</span>
                  </div>
                </div>
                <p className="mt-3 flex items-center gap-1.5 text-xs text-slate-400">
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                  Coupon discounts apply server-side on confirmation.
                </p>
              </div>
            )}
          </aside>
        </div>
      </main>
    </div>
  );
}
