import { useCallback, useEffect, useState } from "react";
import { Loader2, Plus, Power, Trash2 } from "lucide-react";
import Navbar from "../components/Navbar";
import { extractApiError } from "../services/api";
import {
  createPricingRule,
  deletePricingRule,
  fetchPricingRules,
  togglePricingRule,
} from "../services/pricingService";

const RULE_TYPES = [
  "weekend",
  "holiday",
  "seasonal",
  "high_demand",
  "long_duration",
  "early_bird",
];

export default function AdminPricingRulesPage() {
  const [rules, setRules] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    name: "",
    rule_type: "weekend",
    multiplier: "1.15",
    flat_adjustment: "0",
    min_days: "",
    min_advance_days: "",
    start_date: "",
    end_date: "",
    priority: "10",
    description: "",
  });

  const loadRules = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchPricingRules(false);
      setRules(data);
    } catch (err) {
      setError(extractApiError(err, "Unable to load pricing rules."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRules();
  }, [loadRules]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await createPricingRule({
        name: form.name,
        rule_type: form.rule_type,
        multiplier: Number(form.multiplier),
        flat_adjustment: Number(form.flat_adjustment || 0),
        min_days: form.min_days ? Number(form.min_days) : null,
        min_advance_days: form.min_advance_days ? Number(form.min_advance_days) : null,
        start_date: form.start_date || null,
        end_date: form.end_date || null,
        priority: Number(form.priority || 10),
        description: form.description || null,
      });
      setForm({
        name: "",
        rule_type: "weekend",
        multiplier: "1.15",
        flat_adjustment: "0",
        min_days: "",
        min_advance_days: "",
        start_date: "",
        end_date: "",
        priority: "10",
        description: "",
      });
      await loadRules();
    } catch (err) {
      setError(extractApiError(err, "Failed to create pricing rule."));
    }
  };

  const handleToggle = async (id) => {
    await togglePricingRule(id);
    await loadRules();
  };

  const handleDelete = async (id) => {
    await deletePricingRule(id);
    await loadRules();
  };

  const inputClass =
    "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
        <h1 className="text-3xl font-bold text-white">Dynamic Pricing Rules</h1>
        <p className="mt-1 text-sm text-slate-400">
          Configure multipliers and discounts for weekends, holidays, demand surges, and stay
          duration.
        </p>

        {error && (
          <div className="mt-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            {error}
          </div>
        )}

        <form
          onSubmit={handleCreate}
          className="mt-6 space-y-4 rounded-3xl border border-slate-800 bg-slate-900/80 p-6"
        >
          <h2 className="text-base font-bold text-white">Add Pricing Rule</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <label className="text-xs uppercase text-slate-400">Rule Name *</label>
              <input
                type="text"
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className={inputClass}
              />
            </div>
            <div>
              <label className="text-xs uppercase text-slate-400">Type *</label>
              <select
                value={form.rule_type}
                onChange={(e) => setForm({ ...form, rule_type: e.target.value })}
                className={inputClass}
              >
                {RULE_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs uppercase text-slate-400">Multiplier *</label>
              <input
                type="number"
                step="0.01"
                required
                value={form.multiplier}
                onChange={(e) => setForm({ ...form, multiplier: e.target.value })}
                className={inputClass}
              />
            </div>
            <div>
              <label className="text-xs uppercase text-slate-400">Min Days / Advance</label>
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="number"
                  placeholder="Days"
                  value={form.min_days}
                  onChange={(e) => setForm({ ...form, min_days: e.target.value })}
                  className={inputClass}
                />
                <input
                  type="number"
                  placeholder="Adv"
                  value={form.min_advance_days}
                  onChange={(e) => setForm({ ...form, min_advance_days: e.target.value })}
                  className={inputClass}
                />
              </div>
            </div>
            <div>
              <label className="text-xs uppercase text-slate-400">Start Date</label>
              <input
                type="date"
                value={form.start_date}
                onChange={(e) => setForm({ ...form, start_date: e.target.value })}
                className={inputClass}
              />
            </div>
            <div>
              <label className="text-xs uppercase text-slate-400">End Date</label>
              <input
                type="date"
                value={form.end_date}
                onChange={(e) => setForm({ ...form, end_date: e.target.value })}
                className={inputClass}
              />
            </div>
            <div className="sm:col-span-2">
              <label className="text-xs uppercase text-slate-400">Description</label>
              <input
                type="text"
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                className={inputClass}
              />
            </div>
          </div>

          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500"
          >
            <Plus className="h-4 w-4" />
            Add Rule
          </button>
        </form>

        <div className="mt-8 space-y-3">
          {loading ? (
            <div className="flex items-center justify-center py-12 text-slate-400">
              <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-400" />
              Loading rules...
            </div>
          ) : (
            rules.map((r) => (
              <div
                key={r.id}
                className="flex flex-col gap-3 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 sm:flex-row sm:items-center sm:justify-between"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-white">{r.name}</h3>
                    <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-xs text-blue-300">
                      {r.rule_type}
                    </span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        r.is_active
                          ? "bg-emerald-500/15 text-emerald-300"
                          : "bg-slate-800 text-slate-400"
                      }`}
                    >
                      {r.is_active ? "Active" : "Paused"}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-400">
                    Multiplier: {r.multiplier}x • {r.description || "No description"}
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleToggle(r.id)}
                    className="rounded-lg border border-slate-700 p-2 text-slate-300 hover:border-blue-500"
                    title="Toggle rule"
                  >
                    <Power className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(r.id)}
                    className="rounded-lg border border-slate-700 p-2 text-rose-400 hover:border-rose-500"
                    title="Delete rule"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </main>
    </div>
  );
}
