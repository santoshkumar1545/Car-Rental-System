import { useCallback, useEffect, useState } from "react";
import { ClipboardCheck, Download, ImagePlus, Loader2 } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import { extractApiError } from "../services/api";
import {
  createInspection,
  downloadInspectionPdf,
  fetchBookingInspections,
  uploadInspectionImage,
} from "../services/advancedService";
import { fetchBookingById } from "../services/bookingService";

export default function InspectionPage() {
  const { id } = useParams();
  const [booking, setBooking] = useState(null);
  const [inspections, setInspections] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [form, setForm] = useState({
    inspection_type: "pickup",
    odometer_reading: "10000",
    fuel_level_percent: "90",
    exterior_condition: "Good",
    interior_condition: "Good",
    scratches_damages_notes: "",
    tyres_ok: true,
    lights_ok: true,
    brakes_ok: true,
    documents_in_car: true,
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [b, list] = await Promise.all([
        fetchBookingById(id),
        fetchBookingInspections(id),
      ]);
      setBooking(b);
      setInspections(list);
    } catch (err) {
      setError(extractApiError(err, "Unable to load booking inspections."));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");
    try {
      await createInspection({
        booking_id: Number(id),
        inspection_type: form.inspection_type,
        odometer_reading: Number(form.odometer_reading),
        fuel_level_percent: Number(form.fuel_level_percent),
        exterior_condition: form.exterior_condition,
        interior_condition: form.interior_condition,
        scratches_damages_notes: form.scratches_damages_notes || null,
        checklist_json: {
          tyres_ok: form.tyres_ok,
          lights_ok: form.lights_ok,
          brakes_ok: form.brakes_ok,
          documents_in_car: form.documents_in_car,
        },
      });
      setNotice("Digital vehicle inspection recorded and PDF report generated.");
      await loadData();
    } catch (err) {
      setError(extractApiError(err, "Failed to record inspection."));
    } finally {
      setSaving(false);
    }
  };

  const handleUploadPhoto = async (inspectionId, file) => {
    if (!file) return;
    setError("");
    try {
      await uploadInspectionImage(inspectionId, file);
      setNotice("Inspection photo attached.");
      await loadData();
    } catch (err) {
      setError(extractApiError(err, "Unable to upload inspection photo."));
    }
  };

  const inputClass =
    "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between">
          <div>
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-blue-400">
              <ClipboardCheck className="h-4 w-4" />
              Digital Vehicle Inspection
            </span>
            <h1 className="mt-1 text-3xl font-bold text-white">
              {booking ? `${booking.booking_code} — ${booking.vehicle?.brand} ${booking.vehicle?.model}` : "Vehicle Inspection"}
            </h1>
          </div>
          <Link to="/bookings" className="text-sm font-semibold text-blue-400 hover:underline">
            ← Back to Bookings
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

        {loading ? (
          <div className="flex items-center justify-center py-20 text-slate-400">
            <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
            Loading inspections...
          </div>
        ) : (
          <div className="mt-8 grid gap-8 lg:grid-cols-12">
            <form
              onSubmit={handleSubmit}
              className="space-y-4 rounded-3xl border border-slate-800 bg-slate-900/80 p-6 lg:col-span-6"
            >
              <h2 className="text-lg font-bold text-white">Record Condition Checklist</h2>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="text-xs uppercase text-slate-400">Inspection Type</label>
                  <select
                    value={form.inspection_type}
                    onChange={(e) => setForm({ ...form, inspection_type: e.target.value })}
                    className={inputClass}
                  >
                    <option value="pickup">Pickup (Pre-Trip)</option>
                    <option value="return">Return (Post-Trip)</option>
                  </select>
                </div>
                <div>
                  <label className="text-xs uppercase text-slate-400">Odometer (km)</label>
                  <input
                    type="number"
                    min="0"
                    required
                    value={form.odometer_reading}
                    onChange={(e) => setForm({ ...form, odometer_reading: e.target.value })}
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className="text-xs uppercase text-slate-400">Fuel / Charge (%)</label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    required
                    value={form.fuel_level_percent}
                    onChange={(e) => setForm({ ...form, fuel_level_percent: e.target.value })}
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className="text-xs uppercase text-slate-400">Exterior Condition</label>
                  <select
                    value={form.exterior_condition}
                    onChange={(e) => setForm({ ...form, exterior_condition: e.target.value })}
                    className={inputClass}
                  >
                    {["Excellent", "Good", "Minor Scratches", "Damaged"].map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="text-xs uppercase text-slate-400">
                  Existing Scratches / Damages Notes
                </label>
                <textarea
                  rows={2}
                  value={form.scratches_damages_notes}
                  onChange={(e) => setForm({ ...form, scratches_damages_notes: e.target.value })}
                  placeholder="Document any scratches, dents, or tyre marks..."
                  className={inputClass}
                />
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs text-slate-300">
                {[
                  ["tyres_ok", "Tyres & Spare OK"],
                  ["lights_ok", "Lights & Indicators OK"],
                  ["brakes_ok", "Brakes & Wipers OK"],
                  ["documents_in_car", "RC & Insurance Inside"],
                ].map(([key, label]) => (
                  <label key={key} className="flex items-center gap-2 rounded-xl bg-slate-950 p-2.5">
                    <input
                      type="checkbox"
                      checked={form[key]}
                      onChange={(e) => setForm({ ...form, [key]: e.target.checked })}
                    />
                    {label}
                  </label>
                ))}
              </div>

              <button
                type="submit"
                disabled={saving}
                className="w-full rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60"
              >
                {saving ? "Saving..." : "Submit Inspection & Generate Report"}
              </button>
            </form>

            <div className="space-y-4 lg:col-span-6">
              <h2 className="text-lg font-bold text-white">
                Recorded Inspections ({inspections.length})
              </h2>
              {inspections.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-slate-800 bg-slate-900/40 p-8 text-center text-sm text-slate-500">
                  No pickup or return inspections recorded yet.
                </div>
              ) : (
                inspections.map((insp) => (
                  <div
                    key={insp.id}
                    className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5"
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <span className="rounded-full bg-blue-500/15 px-2.5 py-0.5 text-xs font-bold uppercase text-blue-300">
                          {insp.inspection_type}
                        </span>
                        <p className="mt-1 text-xs text-slate-400">
                          {new Date(insp.inspected_at).toLocaleString()}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => downloadInspectionPdf(insp.id)}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-slate-800 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                      >
                        <Download className="h-3.5 w-3.5" />
                        PDF Report
                      </button>
                    </div>

                    <div className="mt-3 grid grid-cols-3 gap-2 text-xs text-slate-300">
                      <div>Odometer: {insp.odometer_reading} km</div>
                      <div>Fuel: {insp.fuel_level_percent}%</div>
                      <div>Exterior: {insp.exterior_condition}</div>
                    </div>

                    {insp.scratches_damages_notes && (
                      <p className="mt-2 text-xs text-slate-400">
                        Notes: {insp.scratches_damages_notes}
                      </p>
                    )}

                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      {insp.images?.map((img) => (
                        <img
                          key={img.id}
                          src={img.image_url}
                          alt="Inspection"
                          className="h-12 w-16 rounded-lg border border-slate-700 object-cover"
                        />
                      ))}
                      <label className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1.5 text-xs text-slate-300 hover:border-blue-500">
                        <ImagePlus className="h-3.5 w-3.5" />
                        Add Photo
                        <input
                          type="file"
                          accept=".jpg,.jpeg,.png,.webp"
                          className="hidden"
                          onChange={(e) => handleUploadPhoto(insp.id, e.target.files?.[0])}
                        />
                      </label>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
