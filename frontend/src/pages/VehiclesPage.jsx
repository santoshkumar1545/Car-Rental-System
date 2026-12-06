import { useCallback, useEffect, useState } from "react";
import { CarFront, Filter, Loader2, RotateCcw, Search, SlidersHorizontal } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import CompareTray from "../components/CompareTray";
import Navbar from "../components/Navbar";
import VehicleCard from "../components/VehicleCard";
import { useAuth } from "../context/AuthContext";
import {
  fetchCategories,
  fetchFilterMeta,
  fetchLocations,
  fetchMyFavouriteIds,
  fetchVehicles,
  toggleVehicleFavourite,
} from "../services/vehicleService";

const SORT_OPTIONS = [
  { value: "newest", label: "Newest Arrivals" },
  { value: "price_asc", label: "Lowest Price" },
  { value: "price_desc", label: "Highest Price" },
  { value: "popular", label: "Most Popular" },
  { value: "rating_desc", label: "Highest Rated" },
];

export default function VehiclesPage() {
  const { isAuthenticated } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();

  const [filters, setFilters] = useState({
    search: searchParams.get("search") || "",
    category: searchParams.get("category") || "",
    location_id: searchParams.get("location_id") || "",
    fuel_type: searchParams.get("fuel_type") || "",
    transmission: searchParams.get("transmission") || "",
    brand: searchParams.get("brand") || "",
    min_price: searchParams.get("min_price") || "",
    max_price: searchParams.get("max_price") || "",
    min_seats: searchParams.get("min_seats") || "",
    min_rating: searchParams.get("min_rating") || "",
    availability_status: searchParams.get("availability_status") || "",
    sort_by: searchParams.get("sort_by") || "newest",
  });

  const [showMobileFilters, setShowMobileFilters] = useState(false);
  const [categories, setCategories] = useState([]);
  const [locations, setLocations] = useState([]);
  const [meta, setMeta] = useState({ brands: [], seat_options: [], fuel_types: [], transmissions: [] });
  const [vehicles, setVehicles] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [favouriteIds, setFavouriteIds] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetchCategories().catch(() => []),
      fetchLocations().catch(() => []),
      fetchFilterMeta().catch(() => ({
        brands: [],
        seat_options: [],
        fuel_types: ["Petrol", "Diesel", "Electric", "Hybrid"],
        transmissions: ["Automatic", "Manual"],
      })),
    ]).then(([cats, locs, filterMeta]) => {
      setCategories(cats);
      setLocations(locs);
      if (filterMeta) setMeta(filterMeta);
    });
  }, []);

  const loadVehicles = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchVehicles({
        ...filters,
        page,
        page_size: 12,
      });
      setVehicles(data.items || []);
      setTotal(data.total || 0);
    } finally {
      setLoading(false);
    }
  }, [filters, page]);

  useEffect(() => {
    loadVehicles();
  }, [loadVehicles]);

  useEffect(() => {
    if (!isAuthenticated) {
      setFavouriteIds([]);
      return;
    }
    fetchMyFavouriteIds()
      .then(setFavouriteIds)
      .catch(() => setFavouriteIds([]));
  }, [isAuthenticated]);

  const updateFilter = (key, value) => {
    setPage(1);
    const next = { ...filters, [key]: value };
    setFilters(next);

    const nextParams = new URLSearchParams();
    Object.entries(next).forEach(([k, v]) => {
      if (v) nextParams.set(k, v);
    });
    setSearchParams(nextParams);
  };

  const resetFilters = () => {
    const empty = {
      search: "",
      category: "",
      location_id: "",
      fuel_type: "",
      transmission: "",
      brand: "",
      min_price: "",
      max_price: "",
      min_seats: "",
      min_rating: "",
      availability_status: "",
      sort_by: "newest",
    };
    setPage(1);
    setFilters(empty);
    setSearchParams({});
  };

  const handleToggleFavourite = async (vehicleId) => {
    if (!isAuthenticated) return;
    const isFav = await toggleVehicleFavourite(vehicleId);
    setFavouriteIds((prev) =>
      isFav ? [...new Set([...prev, vehicleId])] : prev.filter((id) => id !== vehicleId)
    );
  };

  const selectClass =
    "mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none";

  const totalPages = Math.max(1, Math.ceil(total / 12));

  return (
    <div className="min-h-screen bg-slate-950 pb-24 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-3xl font-bold text-white">Discover & Filter Fleet</h1>
            <p className="mt-1 text-sm text-slate-400">
              {total} {total === 1 ? "vehicle" : "vehicles"} matched • Select up to 3 cars to compare
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setShowMobileFilters((p) => !p)}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-sm font-medium text-slate-200 lg:hidden"
            >
              <Filter className="h-4 w-4 text-blue-400" />
              Filters
            </button>

            <div className="flex items-center gap-2">
              <SlidersHorizontal className="hidden h-4 w-4 text-slate-400 sm:block" />
              <select
                value={filters.sort_by}
                onChange={(e) => updateFilter("sort_by", e.target.value)}
                aria-label="Sort vehicles"
                className="rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
              >
                {SORT_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        <div className="mt-8 grid gap-8 lg:grid-cols-12">
          <aside
            className={`space-y-5 rounded-3xl border border-slate-800 bg-slate-900/70 p-6 lg:col-span-3 lg:block ${
              showMobileFilters ? "block" : "hidden"
            }`}
          >
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold uppercase tracking-wider text-white">Filters</h2>
              <button
                type="button"
                onClick={resetFilters}
                className="inline-flex items-center gap-1 text-xs font-medium text-blue-400 hover:text-blue-300"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Reset
              </button>
            </div>

            <div>
              <label className="text-xs font-semibold uppercase text-slate-400">Search</label>
              <div className="mt-1.5 flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2">
                <Search className="h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  placeholder="Brand or model..."
                  value={filters.search}
                  onChange={(e) => updateFilter("search", e.target.value)}
                  className="w-full bg-transparent text-sm text-white placeholder-slate-500 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="text-xs font-semibold uppercase text-slate-400">
                Daily Price Range (₹)
              </label>
              <div className="mt-1.5 grid grid-cols-2 gap-2">
                <input
                  type="number"
                  min="0"
                  placeholder="Min"
                  value={filters.min_price}
                  onChange={(e) => updateFilter("min_price", e.target.value)}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:outline-none"
                />
                <input
                  type="number"
                  min="0"
                  placeholder="Max"
                  value={filters.max_price}
                  onChange={(e) => updateFilter("max_price", e.target.value)}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="text-xs font-semibold uppercase text-slate-400">Category</label>
              <select
                value={filters.category}
                onChange={(e) => updateFilter("category", e.target.value)}
                className={selectClass}
              >
                <option value="">All Categories</option>
                {categories.map((cat) => (
                  <option key={cat.id} value={cat.slug}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold uppercase text-slate-400">Fuel Type</label>
              <select
                value={filters.fuel_type}
                onChange={(e) => updateFilter("fuel_type", e.target.value)}
                className={selectClass}
              >
                <option value="">All Fuels</option>
                {meta.fuel_types.map((f) => (
                  <option key={f} value={f}>
                    {f}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold uppercase text-slate-400">Transmission</label>
              <select
                value={filters.transmission}
                onChange={(e) => updateFilter("transmission", e.target.value)}
                className={selectClass}
              >
                <option value="">Any Transmission</option>
                {meta.transmissions.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold uppercase text-slate-400">Minimum Seats</label>
              <select
                value={filters.min_seats}
                onChange={(e) => updateFilter("min_seats", e.target.value)}
                className={selectClass}
              >
                <option value="">Any Seats</option>
                <option value="4">4+ Seats</option>
                <option value="5">5+ Seats</option>
                <option value="7">7+ Seats</option>
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold uppercase text-slate-400">Brand</label>
              <select
                value={filters.brand}
                onChange={(e) => updateFilter("brand", e.target.value)}
                className={selectClass}
              >
                <option value="">All Brands</option>
                {meta.brands.map((b) => (
                  <option key={b} value={b}>
                    {b}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold uppercase text-slate-400">
                Customer Rating
              </label>
              <select
                value={filters.min_rating}
                onChange={(e) => updateFilter("min_rating", e.target.value)}
                className={selectClass}
              >
                <option value="">Any Rating</option>
                <option value="4.5">4.5★ & above</option>
                <option value="4">4.0★ & above</option>
                <option value="3">3.0★ & above</option>
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold uppercase text-slate-400">Pickup Hub</label>
              <select
                value={filters.location_id}
                onChange={(e) => updateFilter("location_id", e.target.value)}
                className={selectClass}
              >
                <option value="">All Hubs</option>
                {locations.map((loc) => (
                  <option key={loc.id} value={loc.id}>
                    {loc.city} — {loc.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold uppercase text-slate-400">Availability</label>
              <select
                value={filters.availability_status}
                onChange={(e) => updateFilter("availability_status", e.target.value)}
                className={selectClass}
              >
                <option value="">All Statuses</option>
                <option value="Available">Available Only</option>
              </select>
            </div>
          </aside>

          <section className="lg:col-span-9">
            {loading ? (
              <div className="flex items-center justify-center py-24 text-slate-400">
                <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
                Searching fleet...
              </div>
            ) : vehicles.length === 0 ? (
              <div className="rounded-3xl border border-dashed border-slate-800 bg-slate-900/40 p-14 text-center">
                <CarFront className="mx-auto h-12 w-12 text-slate-600" />
                <h2 className="mt-4 text-lg font-semibold text-white">No matching vehicles</h2>
                <p className="mt-1 text-sm text-slate-400">
                  Adjust or reset your filters to view more available cars.
                </p>
                <button
                  type="button"
                  onClick={resetFilters}
                  className="mt-4 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white"
                >
                  Reset All Filters
                </button>
              </div>
            ) : (
              <>
                <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
                  {vehicles.map((vehicle) => (
                    <VehicleCard
                      key={vehicle.id}
                      vehicle={vehicle}
                      isFavourite={favouriteIds.includes(vehicle.id)}
                      onToggleFavourite={isAuthenticated ? handleToggleFavourite : null}
                      showFavourite={isAuthenticated}
                    />
                  ))}
                </div>

                {totalPages > 1 && (
                  <div className="mt-8 flex items-center justify-center gap-3">
                    <button
                      type="button"
                      disabled={page <= 1}
                      onClick={() => setPage((p) => p - 1)}
                      className="rounded-xl border border-slate-700 px-4 py-2 text-xs font-semibold text-slate-200 disabled:opacity-40"
                    >
                      Previous
                    </button>
                    <span className="text-xs text-slate-400">
                      Page {page} of {totalPages}
                    </span>
                    <button
                      type="button"
                      disabled={page >= totalPages}
                      onClick={() => setPage((p) => p + 1)}
                      className="rounded-xl border border-slate-700 px-4 py-2 text-xs font-semibold text-slate-200 disabled:opacity-40"
                    >
                      Next
                    </button>
                  </div>
                )}
              </>
            )}
          </section>
        </div>
      </main>
      <CompareTray />
    </div>
  );
}
