import {
  Activity,
  Calculator,
  CalendarCheck,
  Car,
  Cpu,
  Database,
  Layers,
  RefreshCw,
  Shield,
  Sparkles,
} from "lucide-react";
import Navbar from "../components/Navbar";
import StatusBadge from "../components/StatusBadge";
import { useHealthCheck } from "../hooks/useHealthCheck";

const ARCHITECTURE_PILLARS = [
  {
    icon: Layers,
    title: "Modular React + Tailwind UI",
    description:
      "Component-driven architecture separating pages, hooks, services, and context for scalable feature delivery.",
  },
  {
    icon: Cpu,
    title: "FastAPI REST Core",
    description:
      "Layered routes, controllers, schemas, services, and centralized exception middleware with OpenAPI docs.",
  },
  {
    icon: Database,
    title: "MySQL + SQLAlchemy ORM",
    description:
      "Prepared relational configuration for normalized fleet, booking, pricing, inspection, and loyalty schemas.",
  },
  {
    icon: Shield,
    title: "Security-First Foundation",
    description:
      "Environment-isolated secrets, strict CORS policy, standardized validation, and role-based access scaffolding.",
  },
];

const UPCOMING_MODULES = [
  { icon: Database, name: "Normalized MySQL Schema", phase: "Phase 2" },
  { icon: Shield, name: "JWT & Google OAuth Auth", phase: "Phase 3" },
  { icon: Car, name: "Fleet Discovery & Filters", phase: "Phases 4–5" },
  { icon: CalendarCheck, name: "Smart Availability & Booking", phase: "Phase 6" },
  { icon: Calculator, name: "Dynamic Pricing & Trip Cost", phase: "Phase 7" },
  { icon: Sparkles, name: "AI Recommendations & Assistant", phase: "Phase 11" },
];

export default function SetupStatusPage() {
  const { health, loading, error, refresh } = useHealthCheck();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />

      <main className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <section className="rounded-3xl border border-slate-800 bg-gradient-to-br from-slate-900 via-slate-900 to-blue-950/40 p-8 shadow-2xl sm:p-10">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
            <div className="max-w-2xl space-y-4">
              <div className="inline-flex items-center gap-2 rounded-full border border-blue-500/30 bg-blue-500/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-blue-300">
                <Activity className="h-3.5 w-3.5" />
                System Foundation Active
              </div>
              <h1 className="text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
                DriveEase Smart Car Rental Management System
              </h1>
              <p className="text-base leading-relaxed text-slate-300">
                Phase 1 establishes the decoupled React + Tailwind CSS frontend and
                FastAPI backend architecture with health monitoring, centralized error
                handling, and environment-driven configuration.
              </p>
            </div>

            <div className="w-full max-w-sm rounded-2xl border border-slate-800 bg-slate-950/80 p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Backend API Status
                </span>
                <StatusBadge
                  loading={loading}
                  error={error}
                  label={health ? `Healthy v${health.version}` : "Connected"}
                />
              </div>

              <div className="mt-4 space-y-2 text-sm">
                <div className="flex justify-between text-slate-400">
                  <span>Service</span>
                  <span className="font-medium text-slate-200">
                    {health?.service || "DriveEase"}
                  </span>
                </div>
                <div className="flex justify-between text-slate-400">
                  <span>Environment</span>
                  <span className="font-medium text-slate-200">
                    {health?.environment || "—"}
                  </span>
                </div>
                <div className="flex justify-between text-slate-400">
                  <span>Endpoint</span>
                  <span className="font-mono text-xs text-blue-400">/api/v1/health</span>
                </div>
              </div>

              {error && (
                <p className="mt-3 rounded-lg border border-rose-500/20 bg-rose-500/10 p-2.5 text-xs text-rose-300">
                  {error}. Start the FastAPI server on port 8000 to verify live connectivity.
                </p>
              )}

              <button
                type="button"
                onClick={refresh}
                className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-400 focus:ring-offset-2 focus:ring-offset-slate-950"
              >
                <RefreshCw className="h-4 w-4" />
                Re-check Backend Health
              </button>
            </div>
          </div>
        </section>

        <section className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {ARCHITECTURE_PILLARS.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.title}
                className="rounded-2xl border border-slate-800/90 bg-slate-900/70 p-6 transition hover:border-blue-500/40"
              >
                <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-blue-500/10 text-blue-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h2 className="text-base font-semibold text-white">{item.title}</h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">
                  {item.description}
                </p>
              </div>
            );
          })}
        </section>

        <section className="mt-10 rounded-2xl border border-slate-800 bg-slate-900/50 p-6 sm:p-8">
          <h2 className="text-lg font-bold text-white">Platform Delivery Roadmap</h2>
          <p className="mt-1 text-sm text-slate-400">
            Upcoming modules built incrementally on top of this Phase 1 foundation.
          </p>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {UPCOMING_MODULES.map((mod) => {
              const Icon = mod.icon;
              return (
                <div
                  key={mod.name}
                  className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 px-4 py-3.5"
                >
                  <div className="flex items-center gap-3">
                    <Icon className="h-4 w-4 text-blue-400" />
                    <span className="text-sm font-medium text-slate-200">{mod.name}</span>
                  </div>
                  <span className="rounded-md bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-300">
                    {mod.phase}
                  </span>
                </div>
              );
            })}
          </div>
        </section>
      </main>
    </div>
  );
}
