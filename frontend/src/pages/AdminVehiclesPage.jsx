import { useCallback, useEffect, useState } from "react";
import { ImagePlus, Loader2, Pencil, Plus, Trash2 } from "lucide-react";
import Navbar from "../components/Navbar";
import { extractApiError } from "../services/api";
import {
  createVehicle,
  deleteVehicle,
  fetchCategories,
  fetchLocations,
  fetchVehicles,
  updateVehicle,
  updateVehicleAvailability,
  uploadVehicleImage,
} from "../services/vehicleService";

const INITIAL_FORM = {
  category_id: "",
  location_id: "",
  brand: "",
  model: "",
  manufacturing_year: 2025,
  registration_number: "",
  color: "",
  fuel_type: "Petrol",
  transmission: "Automatic",
  seating_capacity: 5,
  mileage_kmpl: 18,
  boot_space_liters: 350,
  daily_rate: 2500,
  security_deposit: 5000,
  allows_multi_location_return: false,
  description: "",
  rental_conditions: "",
  primary_image_url: "",
};

export default function AdminVehiclesPage() {
  const [vehicles, setVehicles] = useState([]);
  const [categories, setCategories] = useState([]);
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const [editingId, setEditingId] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(INITIAL_FORM);
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [carsPage, cats, locs] = await Promise.all([
        fetchVehicles({ page_size: 50 }),
        fetchCategories(),
        fetchLocations(),
      ]);
      setVehicles(carsPage.items || []);
      setCategories(cats);
      setLocations(locs);
      if (cats.length && !form.category_id) {
        setForm((p) => ({ ...p, category_id: cats[0].id }));
      }
      if (locs.length && !form.location_id) {
        setForm((p) => ({ ...p, location_id: locs[0].id }));
      }
    } catch (err) {
      setError(extractApiError(err, "Failed to load fleet data."));
    } finally {
      setLoading(false);
    }
  }, [form.category_id, form.location_id]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openAddForm = () => {
    setEditingId(null);
    setForm({
      ...INITIAL_FORM,
      category_id: categories[0]?.id || "",
      location_id: locations[0]?.id || "",
    });
    setShowForm(true);
    setError("");
  };

  const openEditForm = (v) => {
    setEditingId(v.id);
    setForm({
      category_id: v.category?.id || "",
      location_id: v.location?.id || "",
      brand: v.brand,
      model: v.model,
      manufacturing_year: v.manufacturing_year,
      registration_number: v.registration_number,
      color: v.color || "",
      fuel_type: v.fuel_type,
      transmission: v.transmission,
      seating_capacity: v.seating_capacity,
      mileage_kmpl: Number(v.mileage_kmpl),
      boot_space_liters: v.boot_space_liters || 0,
      daily_rate: Number(v.daily_rate),
      security_deposit: Number(v.security_deposit),
      allows_multi_location_return: v.allows_multi_location_return,
      description: "",
      rental_conditions: "",
      primary_image_url: "",
    });
    setShowForm(true);
    setError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const payload = {
        ...form,
        category_id: Number(form.category_id),
        location_id: Number(form.location_id),
        manufacturing_year: Number(form.manufacturing_year),
        seating_capacity: Number(form.seating_capacity),
        mileage_kmpl: Number(form.mileage_kmpl),
        boot_space_liters: Number(form.boot_space_liters),
        daily_rate: Number(form.daily_rate),
        security_deposit: Number(form.security_deposit),
      };
      if (editingId) {
        delete payload.registration_number;
        delete payload.primary_image_url;
        await updateVehicle(editingId, payload);
        setMessage("Vehicle updated successfully.");
      } else {
        await createVehicle(payload);
        setMessage("Vehicle added to fleet.");
      }
      setShowForm(false);
      await loadData();
    } catch (err) {
      setError(extractApiError(err, "Failed to save vehicle."));
    } finally {
      setSaving(false);
    }
  };

  const handleAvailabilityChange = async (vehicleId, newStatus) => {
    setError("");
    try {
      await updateVehicleAvailability(vehicleId, newStatus);
      setMessage("Availability updated.");
      await loadData();
    } catch (err) {
      setError(extractApiError(err, "Unable to update availability."));
    }
  };

  const handleDelete = async (vehicleId) => {
    setError("");
    try {
      await deleteVehicle(vehicleId);
      setMessage("Vehicle deleted.");
      await loadData();
    } catch (err) {
      setError(extractApiError(err, "Unable to delete vehicle."));
    }
  };

  const handleImageUpload = async (vehicleId, file) => {
    if (!file) return;
    setError("");
    try {
      await uploadVehicleImage(vehicleId, file, true);
      setMessage("Vehicle image uploaded.");
      await loadData();
    } catch (err) {
      setError(extractApiError(err, "Image upload failed."));
    }
  };

  const inputClass =
    "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-3xl font-bold text-white">Fleet Management</h1>
            <p className="mt-1 text-sm text-slate-400">
              Add, edit, upload images, and manage availability across rental hubs.
            </p>
          </div>
          <button
            type="button"
            onClick={openAddForm}
            className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-500"
          >
            <Plus className="h-4 w-4" />
            Add Vehicle
          </button>
        </div>

        {error && (
          <div className="mt-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            {error}
          </div>
        )}
        {message && (
          <div className="mt-5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
            {message}
          </div>
        )}

        {showForm && (
          <form
            onSubmit={handleSubmit}
            className="mt-6 space-y-4 rounded-3xl border border-slate-800 bg-slate-900/90 p-6"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-white">
                {editingId ? "Edit Vehicle" : "Add New Vehicle"}
              </h2>
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="text-sm text-slate-400 hover:text-white"
              >
                Cancel
              </button>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">Category</label>
                <select
                  value={form.category_id}
                  onChange={(e) => setForm({ ...form, category_id: e.target.value })}
                  className={inputClass}
                >
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">Hub</label>
                <select
                  value={form.location_id}
                  onChange={(e) => setForm({ ...form, location_id: e.target.value })}
                  className={inputClass}
                >
                  {locations.map((l) => (
                    <option key={l.id} value={l.id}>
                      {l.city} — {l.code}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">Brand</label>
                <input
                  type="text"
                  required
                  value={form.brand}
                  onChange={(e) => setForm({ ...form, brand: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">Model</label>
                <input
                  type="text"
                  required
                  value={form.model}
                  onChange={(e) => setForm({ ...form, model: e.target.value })}
                  className={inputClass}
                />
              </div>

              {!editingId && (
                <div>
                  <label className="text-xs font-semibold uppercase text-slate-400">
                    Registration #
                  </label>
                  <input
                    type="text"
                    required
                    value={form.registration_number}
                    onChange={(e) => setForm({ ...form, registration_number: e.target.value })}
                    className={inputClass}
                  />
                </div>
              )}

              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">Year</label>
                <input
                  type="number"
                  required
                  value={form.manufacturing_year}
                  onChange={(e) => setForm({ ...form, manufacturing_year: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">Fuel</label>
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
                  Transmission
                </label>
                <select
                  value={form.transmission}
                  onChange={(e) => setForm({ ...form, transmission: e.target.value })}
                  className={inputClass}
                >
                  {["Automatic", "Manual"].map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">Seats</label>
                <input
                  type="number"
                  required
                  value={form.seating_capacity}
                  onChange={(e) => setForm({ ...form, seating_capacity: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">Mileage</label>
                <input
                  type="number"
                  step="0.1"
                  required
                  value={form.mileage_kmpl}
                  onChange={(e) => setForm({ ...form, mileage_kmpl: e.target.value })}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Daily Rate (₹)
                </label>
                <input
                  type="number"
                  required
                  value={form.daily_rate}
                  onChange={(e) => setForm({ ...form, daily_rate: e.target.value })}
                  className={inputClass}
                />
              </div>
              {!editingId && (
                <div>
                  <label className="text-xs font-semibold uppercase text-slate-400">
                    Primary Image URL
                  </label>
                  <input
                    type="url"
                    value={form.primary_image_url}
                    onChange={(e) => setForm({ ...form, primary_image_url: e.target.value })}
                    className={inputClass}
                  />
                </div>
              )}
            </div>

            <button
              type="submit"
              disabled={saving}
              className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60"
            >
              {saving ? "Saving..." : editingId ? "Save Changes" : "Create Vehicle"}
            </button>
          </form>
        )}

        <div className="mt-8 overflow-x-auto rounded-2xl border border-slate-800 bg-slate-900/70">
          {loading ? (
            <div className="flex items-center justify-center py-16 text-slate-400">
              <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
              Loading fleet...
            </div>
          ) : (
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 bg-slate-950/70 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-4 py-3.5">Vehicle</th>
                  <th className="px-4 py-3.5">Category / Hub</th>
                  <th className="px-4 py-3.5">Specs</th>
                  <th className="px-4 py-3.5">Rate</th>
                  <th className="px-4 py-3.5">Availability</th>
                  <th className="px-4 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {vehicles.map((v) => (
                  <tr key={v.id} className="hover:bg-slate-900/90">
                    <td className="px-4 py-4">
                      <p className="font-semibold text-white">
                        {v.brand} {v.model}
                      </p>
                      <p className="text-xs text-slate-400">
                        {v.registration_number} • {v.manufacturing_year}
                      </p>
                    </td>
                    <td className="px-4 py-4 text-xs text-slate-300">
                      <p>{v.category?.name}</p>
                      <p className="text-slate-400">{v.location?.city}</p>
                    </td>
                    <td className="px-4 py-4 text-xs text-slate-300">
                      {v.fuel_type} • {v.transmission} • {v.seating_capacity} seats
                    </td>
                    <td className="px-4 py-4 font-semibold text-white">
                      ₹{Number(v.daily_rate).toLocaleString("en-IN")}
                    </td>
                    <td className="px-4 py-4">
                      <select
                        value={v.availability_status}
                        onChange={(e) => handleAvailabilityChange(v.id, e.target.value)}
                        className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                      >
                        {["Available", "Rented", "Maintenance", "Inactive"].map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="px-4 py-4">
                      <div className="flex items-center justify-end gap-2">
                        <label
                          title="Upload primary photo"
                          className="cursor-pointer rounded-lg border border-slate-700 p-2 text-slate-300 hover:border-blue-500 hover:text-white"
                        >
                          <ImagePlus className="h-4 w-4" />
                          <input
                            type="file"
                            accept=".jpg,.jpeg,.png,.webp"
                            className="hidden"
                            onChange={(e) => handleImageUpload(v.id, e.target.files?.[0])}
                          />
                        </label>
                        <button
                          type="button"
                          onClick={() => openEditForm(v)}
                          className="rounded-lg border border-slate-700 p-2 text-slate-300 hover:border-blue-500 hover:text-white"
                          title="Edit vehicle"
                        >
                          <Pencil className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(v.id)}
                          className="rounded-lg border border-slate-700 p-2 text-rose-400 hover:border-rose-500"
                          title="Delete vehicle"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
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
