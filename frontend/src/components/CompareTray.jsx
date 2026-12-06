import { ArrowRight, Scale, X } from "lucide-react";
import { Link } from "react-router-dom";
import { useComparison } from "../context/ComparisonContext";

export default function CompareTray() {
  const { compareItems, limitNotice, removeCompare, clearCompare } = useComparison();

  if (compareItems.length === 0) return null;

  return (
    <div className="fixed bottom-4 left-1/2 z-40 w-[94%] max-w-4xl -translate-x-1/2 rounded-2xl border border-blue-500/40 bg-slate-900/95 p-4 shadow-2xl backdrop-blur-md">
      {limitNotice && (
        <p className="mb-2 text-xs font-medium text-amber-300">{limitNotice}</p>
      )}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-blue-300">
            <Scale className="h-4 w-4" />
            Compare ({compareItems.length}/3)
          </span>
          {compareItems.map((car) => (
            <span
              key={car.id}
              className="inline-flex items-center gap-1.5 rounded-full border border-slate-700 bg-slate-950 px-3 py-1 text-xs font-medium text-slate-200"
            >
              {car.brand} {car.model}
              <button
                type="button"
                onClick={() => removeCompare(car.id)}
                className="text-slate-400 hover:text-rose-300"
                aria-label={`Remove ${car.model}`}
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </span>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={clearCompare}
            className="rounded-xl border border-slate-700 px-3 py-2 text-xs font-medium text-slate-300 hover:text-white"
          >
            Clear
          </button>
          <Link
            to="/compare"
            className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              compareItems.length >= 2
                ? "bg-blue-600 text-white hover:bg-blue-500"
                : "pointer-events-none bg-slate-800 text-slate-500"
            }`}
          >
            <span>Compare Now</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>
    </div>
  );
}
