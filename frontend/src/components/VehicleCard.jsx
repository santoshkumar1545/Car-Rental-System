import {
  CarFront,
  Fuel,
  Gauge,
  Heart,
  MapPin,
  Scale,
  Settings2,
  Star,
  Users,
} from "lucide-react";
import { Link } from "react-router-dom";
import { useComparison } from "../context/ComparisonContext";

const STATUS_STYLES = {
  Available: "border-emerald-500/30 bg-emerald-500/15 text-emerald-300",
  Rented: "border-amber-500/30 bg-amber-500/15 text-amber-300",
  Maintenance: "border-rose-500/30 bg-rose-500/15 text-rose-300",
  Inactive: "border-slate-600 bg-slate-800 text-slate-400",
};

export default function VehicleCard({
  vehicle,
  isFavourite = false,
  onToggleFavourite,
  showFavourite = true,
}) {
  const { isSelected, toggleCompare } = useComparison();
  const compared = isSelected(vehicle.id);

  const primaryImage =
    vehicle.images?.find((img) => img.is_primary)?.image_url ||
    vehicle.images?.[0]?.image_url;

  const statusStyle = STATUS_STYLES[vehicle.availability_status] || STATUS_STYLES.Available;
  const mileageUnit = vehicle.fuel_type === "Electric" ? "km/kWh" : "km/l";

  return (
    <article className="group flex flex-col overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/80 transition hover:border-blue-500/50 hover:shadow-xl hover:shadow-blue-950/30">
      <div className="relative aspect-[16/10] w-full overflow-hidden bg-slate-950">
        {primaryImage ? (
          <img
            src={primaryImage}
            alt={`${vehicle.brand} ${vehicle.model}`}
            className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center text-slate-700">
            <CarFront className="h-14 w-14" />
          </div>
        )}

        <div className="absolute left-3 top-3 flex items-center gap-2">
          <span className="rounded-full bg-slate-950/80 px-2.5 py-1 text-xs font-semibold text-slate-200 backdrop-blur">
            {vehicle.category?.name}
          </span>
          <span
            className={`rounded-full border px-2.5 py-1 text-xs font-semibold backdrop-blur ${statusStyle}`}
          >
            {vehicle.availability_status}
          </span>
        </div>

        <div className="absolute right-3 top-3 flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => toggleCompare(vehicle)}
            aria-label="Compare vehicle"
            title={compared ? "Remove from comparison" : "Add to comparison"}
            className={`flex h-9 w-9 items-center justify-center rounded-full backdrop-blur transition ${
              compared
                ? "bg-blue-600 text-white"
                : "bg-slate-950/75 text-slate-200 hover:bg-slate-900"
            }`}
          >
            <Scale className="h-4 w-4" />
          </button>

          {showFavourite && onToggleFavourite && (
            <button
              type="button"
              onClick={() => onToggleFavourite(vehicle.id)}
              aria-label="Toggle favourite"
              className="flex h-9 w-9 items-center justify-center rounded-full bg-slate-950/75 text-slate-200 backdrop-blur transition hover:bg-slate-900"
            >
              <Heart
                className={`h-4 w-4 ${
                  isFavourite ? "fill-rose-500 text-rose-500" : "text-slate-300"
                }`}
              />
            </button>
          )}
        </div>
      </div>

      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h3 className="text-lg font-bold text-white">
              {vehicle.brand} {vehicle.model}
            </h3>
            <p className="mt-0.5 flex items-center gap-1 text-xs text-slate-400">
              <MapPin className="h-3.5 w-3.5 text-blue-400" />
              {vehicle.location?.city} • {vehicle.manufacturing_year}
            </p>
          </div>
          <div className="flex items-center gap-1 rounded-lg bg-slate-950 px-2 py-1 text-xs font-semibold text-amber-300">
            <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
            <span>{Number(vehicle.average_rating || 0).toFixed(1)}</span>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-2.5 text-xs text-slate-300">
          <div className="flex items-center gap-1.5 rounded-lg bg-slate-950/70 px-2.5 py-2">
            <Fuel className="h-3.5 w-3.5 text-blue-400" />
            <span>{vehicle.fuel_type}</span>
          </div>
          <div className="flex items-center gap-1.5 rounded-lg bg-slate-950/70 px-2.5 py-2">
            <Settings2 className="h-3.5 w-3.5 text-blue-400" />
            <span>{vehicle.transmission}</span>
          </div>
          <div className="flex items-center gap-1.5 rounded-lg bg-slate-950/70 px-2.5 py-2">
            <Users className="h-3.5 w-3.5 text-blue-400" />
            <span>{vehicle.seating_capacity} Seats</span>
          </div>
          <div className="flex items-center gap-1.5 rounded-lg bg-slate-950/70 px-2.5 py-2">
            <Gauge className="h-3.5 w-3.5 text-blue-400" />
            <span>
              {Number(vehicle.mileage_kmpl)} {mileageUnit}
            </span>
          </div>
        </div>

        <div className="mt-5 flex items-center justify-between border-t border-slate-800 pt-4">
          <div>
            <span className="text-xl font-extrabold text-white">
              ₹{Number(vehicle.daily_rate).toLocaleString("en-IN")}
            </span>
            <span className="text-xs text-slate-400"> / day</span>
          </div>
          <Link
            to={`/cars/${vehicle.id}`}
            className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-500"
          >
            View Details
          </Link>
        </div>
      </div>
    </article>
  );
}
