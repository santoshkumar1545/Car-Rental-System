import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Calendar,
  CarFront,
  CheckCircle2,
  Fuel,
  Gauge,
  Heart,
  Loader2,
  MapPin,
  Scale,
  Settings2,
  Shield,
  Star,
  Users,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";
import CompareTray from "../components/CompareTray";
import Navbar from "../components/Navbar";
import { useAuth } from "../context/AuthContext";
import { useComparison } from "../context/ComparisonContext";
import { extractApiError } from "../services/api";
import {
  fetchMyFavouriteIds,
  fetchVehicleById,
  toggleVehicleFavourite,
} from "../services/vehicleService";

export default function VehicleDetailsPage() {
  const { id } = useParams();
  const { isAuthenticated } = useAuth();
  const { isSelected, toggleCompare } = useComparison();
  const [vehicle, setVehicle] = useState(null);
  const [activeImage, setActiveImage] = useState("");
  const [isFavourite, setIsFavourite] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    setError("");
    fetchVehicleById(id)
      .then((data) => {
        setVehicle(data);
        const primary =
          data.images?.find((img) => img.is_primary)?.image_url ||
          data.images?.[0]?.image_url ||
          "";
        setActiveImage(primary);
      })
      .catch((err) => setError(extractApiError(err, "Unable to load vehicle details.")))
      .finally(() => setLoading(false));
  }, [id]);

  useEffect(() => {
    if (!isAuthenticated || !id) return;
    fetchMyFavouriteIds()
      .then((ids) => setIsFavourite(ids.includes(Number(id))))
      .catch(() => {});
  }, [isAuthenticated, id]);

  const handleToggleFavourite = async () => {
    if (!isAuthenticated || !vehicle) return;
    const result = await toggleVehicleFavourite(vehicle.id);
    setIsFavourite(result);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100">
        <Navbar />
        <div className="flex items-center justify-center py-28 text-slate-400">
          <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
          Loading vehicle details...
        </div>
      </div>
    );
  }

  if (error || !vehicle) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100">
        <Navbar />
        <main className="mx-auto max-w-3xl px-4 py-16 text-center">
          <p className="text-rose-300">{error || "Vehicle not found."}</p>
          <Link
            to="/cars"
            className="mt-4 inline-flex items-center gap-2 text-sm font-semibold text-blue-400"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Fleet
          </Link>
        </main>
      </div>
    );
  }

  const featureEntries = Object.entries(vehicle.features_json || {}).filter(([, val]) => Boolean(val));

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <Link
          to="/cars"
          className="inline-flex items-center gap-2 text-sm font-medium text-slate-400 hover:text-white"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Vehicles
        </Link>

        <div className="mt-6 grid gap-8 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-7">
            <div className="aspect-[16/10] overflow-hidden rounded-3xl border border-slate-800 bg-slate-900">
              {activeImage ? (
                <img
                  src={activeImage}
                  alt={`${vehicle.brand} ${vehicle.model}`}
                  className="h-full w-full object-cover"
                />
              ) : (
                <div className="flex h-full items-center justify-center text-slate-700">
                  <CarFront className="h-20 w-20" />
                </div>
              )}
            </div>

            {vehicle.images?.length > 1 && (
              <div className="grid grid-cols-4 gap-3">
                {vehicle.images.map((img) => (
                  <button
                    key={img.id}
                    type="button"
                    onClick={() => setActiveImage(img.image_url)}
                    className={`aspect-[16/10] overflow-hidden rounded-xl border transition ${
                      activeImage === img.image_url
                        ? "border-blue-500 ring-2 ring-blue-500/40"
                        : "border-slate-800 opacity-75 hover:opacity-100"
                    }`}
                  >
                    <img
                      src={img.image_url}
                      alt={img.alt_text || vehicle.model}
                      className="h-full w-full object-cover"
                    />
                  </button>
                ))}
              </div>
            )}

            <div className="rounded-3xl border border-slate-800 bg-slate-900/70 p-6">
              <h2 className="text-lg font-bold text-white">Overview & Rental Conditions</h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-300">
                {vehicle.description || "Well-maintained vehicle inspected prior to every trip."}
              </p>
              {vehicle.rental_conditions && (
                <div className="mt-4 rounded-2xl border border-slate-800 bg-slate-950/70 p-4 text-sm text-slate-300">
                  <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Rental Terms
                  </p>
                  <p className="mt-1">{vehicle.rental_conditions}</p>
                </div>
              )}
            </div>

            <div className="rounded-3xl border border-slate-800 bg-slate-900/70 p-6">
              <h2 className="text-lg font-bold text-white">
                Customer Reviews ({vehicle.total_reviews})
              </h2>
              {vehicle.reviews?.length === 0 ? (
                <p className="mt-2 text-sm text-slate-400">
                  No verified customer reviews yet for this vehicle.
                </p>
              ) : (
                <div className="mt-4 space-y-4">
                  {vehicle.reviews.map((rev) => (
                    <div
                      key={rev.id}
                      className="rounded-2xl border border-slate-800 bg-slate-950/70 p-4"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-semibold text-white">{rev.user_name}</span>
                        <span className="inline-flex items-center gap-1 text-xs font-semibold text-amber-300">
                          <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
                          {rev.rating}/5
                        </span>
                      </div>
                      {rev.title && <p className="mt-1 text-sm font-medium text-slate-200">{rev.title}</p>}
                      {rev.comment && <p className="mt-1 text-sm text-slate-400">{rev.comment}</p>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="space-y-6 lg:col-span-5">
            <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-6 sm:p-8">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className="rounded-full bg-blue-500/15 px-3 py-1 text-xs font-semibold text-blue-300">
                    {vehicle.category?.name}
                  </span>
                  <h1 className="mt-3 text-2xl font-extrabold text-white sm:text-3xl">
                    {vehicle.brand} {vehicle.model}
                  </h1>
                  <p className="mt-1 text-sm text-slate-400">
                    {vehicle.manufacturing_year} • {vehicle.registration_number}
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => toggleCompare(vehicle)}
                    className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                      isSelected(vehicle.id)
                        ? "border-blue-500 bg-blue-600 text-white"
                        : "border-slate-700 bg-slate-950 text-slate-300 hover:border-blue-500"
                    }`}
                  >
                    <Scale className="h-4 w-4" />
                    {isSelected(vehicle.id) ? "In Compare" : "Compare"}
                  </button>

                  {isAuthenticated && (
                    <button
                      type="button"
                      onClick={handleToggleFavourite}
                      className="rounded-xl border border-slate-700 bg-slate-950 p-2.5 text-slate-300 hover:border-rose-500/50"
                      aria-label="Toggle favourite"
                    >
                      <Heart
                        className={`h-5 w-5 ${
                          isFavourite ? "fill-rose-500 text-rose-500" : "text-slate-300"
                        }`}
                      />
                    </button>
                  )}
                </div>
              </div>

              <div className="mt-6 flex items-baseline justify-between rounded-2xl border border-slate-800 bg-slate-950/80 p-4">
                <div>
                  <span className="text-3xl font-extrabold text-white">
                    ₹{Number(vehicle.daily_rate).toLocaleString("en-IN")}
                  </span>
                  <span className="text-sm text-slate-400"> / day</span>
                </div>
                <span className="text-xs text-slate-400">
                  Deposit: ₹{Number(vehicle.security_deposit).toLocaleString("en-IN")}
                </span>
              </div>

              <div className="mt-6 grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                  <p className="flex items-center gap-1.5 text-xs text-slate-400">
                    <Fuel className="h-3.5 w-3.5 text-blue-400" /> Fuel Type
                  </p>
                  <p className="mt-1 font-semibold text-white">{vehicle.fuel_type}</p>
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                  <p className="flex items-center gap-1.5 text-xs text-slate-400">
                    <Settings2 className="h-3.5 w-3.5 text-blue-400" /> Transmission
                  </p>
                  <p className="mt-1 font-semibold text-white">{vehicle.transmission}</p>
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                  <p className="flex items-center gap-1.5 text-xs text-slate-400">
                    <Users className="h-3.5 w-3.5 text-blue-400" /> Seating
                  </p>
                  <p className="mt-1 font-semibold text-white">{vehicle.seating_capacity} Seats</p>
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                  <p className="flex items-center gap-1.5 text-xs text-slate-400">
                    <Gauge className="h-3.5 w-3.5 text-blue-400" /> Mileage
                  </p>
                  <p className="mt-1 font-semibold text-white">
                    {Number(vehicle.mileage_kmpl)}{" "}
                    {vehicle.fuel_type === "Electric" ? "km/kWh" : "km/l"}
                  </p>
                </div>
              </div>

              <div className="mt-5 rounded-2xl border border-slate-800 bg-slate-950/60 p-4">
                <p className="flex items-center gap-2 text-sm font-semibold text-white">
                  <MapPin className="h-4 w-4 text-blue-400" />
                  {vehicle.location?.name}
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  {vehicle.location?.address}, {vehicle.location?.city} •{" "}
                  {vehicle.location?.opening_hours}
                </p>
              </div>

              {featureEntries.length > 0 && (
                <div className="mt-5">
                  <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Key Features
                  </p>
                  <div className="mt-2.5 flex flex-wrap gap-2">
                    {featureEntries.map(([feat]) => (
                      <span
                        key={feat}
                        className="inline-flex items-center gap-1 rounded-full border border-slate-700 bg-slate-950 px-3 py-1 text-xs text-slate-200"
                      >
                        <CheckCircle2 className="h-3 w-3 text-emerald-400" />
                        {feat.replaceAll("_", " ")}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div className="mt-6 space-y-2.5">
                {vehicle.availability_status === "Available" ? (
                  <Link
                    to={`/book/${vehicle.id}`}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-500"
                  >
                    <Calendar className="h-4 w-4" />
                    Book This Vehicle Now
                  </Link>
                ) : (
                  <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
                    Currently <strong>{vehicle.availability_status}</strong>. Check back soon or
                    browse similar vehicles.
                  </div>
                )}
                <div className="flex items-center gap-2 text-xs text-slate-400">
                  <Shield className="h-4 w-4 text-emerald-400" />
                  <span>
                    Multi-location return:{" "}
                    {vehicle.allows_multi_location_return ? "Supported" : "Same hub return"}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
      <CompareTray />
    </div>
  );
}
