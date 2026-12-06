import { useEffect, useState } from "react";
import { CheckCircle2, FileUp, Loader2, Save } from "lucide-react";
import { extractApiError } from "../services/api";
import { uploadDrivingLicence } from "../services/authService";

const CATEGORIES = ["SUV", "Sedan", "Hatchback", "Luxury", "Electric"];
const FUEL_TYPES = ["Petrol", "Diesel", "Electric", "Hybrid"];
const TRANSMISSIONS = ["Automatic", "Manual"];

export default function ProfileForm({
  user,
  profile,
  onSave,
  submitLabel = "Save Profile",
  onSuccessRedirect,
}) {
  const [form, setForm] = useState({
    full_name: "",
    phone_number: "",
    residential_address: "",
    city: "",
    state: "",
    postal_code: "",
    driving_licence_number: "",
    driving_licence_expiry: "",
    preferred_vehicle_category: "SUV",
    preferred_fuel_type: "Petrol",
    preferred_rental_budget: "3000",
    preferred_transmission: "Automatic",
  });
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [licenceDocUrl, setLicenceDocUrl] = useState("");

  useEffect(() => {
    setForm({
      full_name: user?.full_name || "",
      phone_number: user?.phone_number || "",
      residential_address: profile?.residential_address || "",
      city: profile?.city || "",
      state: profile?.state || "",
      postal_code: profile?.postal_code || "",
      driving_licence_number: profile?.driving_licence_number || "",
      driving_licence_expiry: profile?.driving_licence_expiry || "",
      preferred_vehicle_category: profile?.preferred_vehicle_category || "SUV",
      preferred_fuel_type: profile?.preferred_fuel_type || "Petrol",
      preferred_rental_budget: profile?.preferred_rental_budget
        ? String(profile.preferred_rental_budget)
        : "3000",
      preferred_transmission: profile?.preferred_transmission || "Automatic",
    });
    setLicenceDocUrl(profile?.driving_licence_doc_url || "");
  }, [user, profile]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      await onSave({
        ...form,
        preferred_rental_budget: Number(form.preferred_rental_budget),
      });
      setSuccess("Your profile and driving preferences have been saved.");
      onSuccessRedirect?.();
    } catch (err) {
      setError(extractApiError(err, "Unable to save profile details."));
    } finally {
      setSaving(false);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setUploading(true);
    try {
      const res = await uploadDrivingLicence(file);
      setLicenceDocUrl(res.data.driving_licence_doc_url || "");
      setSuccess("Driving licence document uploaded securely.");
    } catch (err) {
      setError(extractApiError(err, "Failed to upload driving licence."));
    } finally {
      setUploading(false);
    }
  };

  const inputClass =
    "mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500";

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}
      {success && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{success}</span>
        </div>
      )}

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Full Name *
          </label>
          <input
            type="text"
            name="full_name"
            required
            value={form.full_name}
            onChange={handleChange}
            className={inputClass}
          />
        </div>
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Phone Number *
          </label>
          <input
            type="tel"
            name="phone_number"
            required
            placeholder="+919876543210"
            value={form.phone_number}
            onChange={handleChange}
            className={inputClass}
          />
        </div>
      </div>

      <div>
        <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Residential Address *
        </label>
        <textarea
          name="residential_address"
          rows={2}
          required
          placeholder="Street, apartment, landmark"
          value={form.residential_address}
          onChange={handleChange}
          className={inputClass}
        />
      </div>

      <div className="grid gap-5 sm:grid-cols-3">
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            City
          </label>
          <input
            type="text"
            name="city"
            value={form.city}
            onChange={handleChange}
            className={inputClass}
          />
        </div>
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            State
          </label>
          <input
            type="text"
            name="state"
            value={form.state}
            onChange={handleChange}
            className={inputClass}
          />
        </div>
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Postal Code
          </label>
          <input
            type="text"
            name="postal_code"
            value={form.postal_code}
            onChange={handleChange}
            className={inputClass}
          />
        </div>
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Driving Licence Number *
          </label>
          <input
            type="text"
            name="driving_licence_number"
            required
            placeholder="KA0120260001122"
            value={form.driving_licence_number}
            onChange={handleChange}
            className={inputClass}
          />
        </div>
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Driving Licence Expiry Date *
          </label>
          <input
            type="date"
            name="driving_licence_expiry"
            required
            value={form.driving_licence_expiry}
            onChange={handleChange}
            className={inputClass}
          />
        </div>
      </div>

      <div className="rounded-2xl border border-slate-800 bg-slate-950/60 p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-medium text-white">Driving Licence Copy (JPG, PNG, PDF)</p>
            <p className="text-xs text-slate-400">
              {licenceDocUrl
                ? `Uploaded: ${licenceDocUrl}`
                : "Upload your licence for faster pickup verification."}
            </p>
          </div>
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-slate-200 transition hover:border-blue-500">
            {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileUp className="h-4 w-4" />}
            <span>{uploading ? "Uploading..." : "Upload File"}</span>
            <input
              type="file"
              accept=".jpg,.jpeg,.png,.pdf"
              onChange={handleFileUpload}
              className="hidden"
            />
          </label>
        </div>
      </div>

      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Preferred Category *
          </label>
          <select
            name="preferred_vehicle_category"
            value={form.preferred_vehicle_category}
            onChange={handleChange}
            className={inputClass}
          >
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Preferred Fuel *
          </label>
          <select
            name="preferred_fuel_type"
            value={form.preferred_fuel_type}
            onChange={handleChange}
            className={inputClass}
          >
            {FUEL_TYPES.map((f) => (
              <option key={f} value={f}>
                {f}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Daily Budget (₹) *
          </label>
          <input
            type="number"
            name="preferred_rental_budget"
            min="500"
            step="100"
            required
            value={form.preferred_rental_budget}
            onChange={handleChange}
            className={inputClass}
          />
        </div>
        <div>
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Transmission *
          </label>
          <select
            name="preferred_transmission"
            value={form.preferred_transmission}
            onChange={handleChange}
            className={inputClass}
          >
            {TRANSMISSIONS.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
      </div>

      <button
        type="submit"
        disabled={saving}
        className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:opacity-60 sm:w-auto"
      >
        {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
        <span>{saving ? "Saving..." : submitLabel}</span>
      </button>
    </form>
  );
}
