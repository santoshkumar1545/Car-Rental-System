import { CheckCircle2, AlertCircle, Loader2 } from "lucide-react";

export default function StatusBadge({ loading, error, label }) {
  if (loading) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-500/30 bg-blue-500/10 px-3 py-1 text-xs font-semibold text-blue-300">
        <Loader2 className="h-3.5 w-3.5 animate-spin" />
        Checking API...
      </span>
    );
  }

  if (error) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-rose-500/30 bg-rose-500/10 px-3 py-1 text-xs font-semibold text-rose-300">
        <AlertCircle className="h-3.5 w-3.5" />
        API Offline
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-semibold text-emerald-300">
      <CheckCircle2 className="h-3.5 w-3.5" />
      {label || "Connected"}
    </span>
  );
}
