import { useEffect, useState } from "react";
import {
  ArrowRight,
  Calculator,
  CalendarCheck,
  CarFront,
  MapPin,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import VehicleCard from "../components/VehicleCard";
import { fetchCategories, fetchLocations, fetchVehicles } from "../services/vehicleService";

const HIGHLIGHTS = [
  {
    icon: Sparkles,
    title: "AI Vehicle Recommendations",
    desc: "Tailored fleet picks matching passenger count, budget, and trip goals.",
  },
  {
    icon: Calculator,
    title: "Transparent Dynamic Pricing",
    desc: "Full cost breakdown with trip fuel estimates before you reserve.",
  },
  {
    icon: CalendarCheck,
    title: "Conflict-Free Availability",
    desc: "Real-time date blocking prevents double bookings across all hubs.",
  },
  {
    icon: ShieldCheck,
    title: "Digital Inspections & Invoices",
    desc: "Verified pickup/return checklists and instant downloadable PDF receipts.",
  },
];

export default function LandingPage() {
  const navigate = useNavigate();
  const [locations, setLocations] = useState([]);
  const [categories, setCategories] = useState([]);
  const [featuredVehicles, setFeaturedVehicles] = useState([]);

  const [search, setSearch] = useState("");
  const [locationId, setLocationId] = useState("");
  const [categorySlug, setCategorySlug] = useState("");

  useEffect(() => {
    Promise.all([
      fetchLocations().catch(() => []),
      fetchCategories().catch(() => []),
      fetchVehicles({ page_size: 3, availability_status: "Available" }).catch(() => ({
        items: [],
      })),
    ]).then(([locs, cats, carsPage]) => {
      setLocations(locs);
      setCategories(cats);
      setFeaturedVehicles(carsPage.items || []);
    });
  }, []);

  const handleQuickSearch = (e) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (search.trim()) params.set("search", search.trim());
    if (locationId) params.set("location_id", locationId);
    if (categorySlug) params.set("category", categorySlug);
    navigate(`/cars?${params.toString()}`);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />

      <main>
        <section className="relative overflow-hidden border-b border-slate-800/80 bg-gradient-to-br from-slate-950 via-slate-900 to-blue-950/40 py-16 sm:py-24">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="max-w-3xl">
              <span className="inline-flex items-center gap-2 rounded-full border border-blue-500/30 bg-blue-500/10 px-3.5 py-1 text-xs font-semibold text-blue-300">
                <CarFront className="h-3.5 w-3.5" />
                Smart Mobility • Multi-Hub Fleet
              </span>
              <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl">
                Drive Smarter with <span className="text-blue-400">DriveEase</span>
              </h1>
              <p className="mt-4 text-base leading-relaxed text-slate-300 sm:text-lg">
                Discover verified SUVs, sedans, hybrids, and electric vehicles with transparent
                pricing, smart availability calendars, and seamless digital pickup.
              </p>
            </div>

            <form
              onSubmit={handleQuickSearch}
              className="mt-10 grid gap-3 rounded-2xl border border-slate-800 bg-slate-900/90 p-4 shadow-2xl sm:grid-cols-2 lg:grid-cols-4"
            >
              <div className="flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5">
                <Search className="h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  placeholder="Brand or model (e.g. XUV700)"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="w-full bg-transparent text-sm text-white placeholder-slate-500 focus:outline-none"
                />
              </div>

              <div className="flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5">
                <MapPin className="h-4 w-4 text-slate-400" />
                <select
                  value={locationId}
                  onChange={(e) => setLocationId(e.target.value)}
                  className="w-full bg-transparent text-sm text-white focus:outline-none"
                >
                  <option value="" className="bg-slate-900">
                    All Pickup Hubs
                  </option>
                  {locations.map((loc) => (
                    <option key={loc.id} value={loc.id} className="bg-slate-900">
                      {loc.city} — {loc.name}
                    </option>
                  ))}
                </select>
              </div>

              <select
                value={categorySlug}
                onChange={(e) => setCategorySlug(e.target.value)}
                className="rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white focus:outline-none"
              >
                <option value="">All Categories</option>
                {categories.map((cat) => (
                  <option key={cat.id} value={cat.slug}>
                    {cat.name}
                  </option>
                ))}
              </select>

              <button
                type="submit"
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-500"
              >
                <span>Explore Fleet</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>
          </div>
        </section>

        <section className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {HIGHLIGHTS.map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.title}
                  className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6"
                >
                  <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/10 text-blue-400">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h2 className="text-base font-semibold text-white">{item.title}</h2>
                  <p className="mt-1.5 text-sm text-slate-400">{item.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        <section className="mx-auto max-w-7xl px-4 pb-16 sm:px-6 lg:px-8">
          <div className="mb-6 flex items-center justify-between">
            <div>
              <h2 className="text-2xl font-bold text-white">Featured Fleet</h2>
              <p className="text-sm text-slate-400">
                Handpicked vehicles ready for immediate pickup
              </p>
            </div>
            <Link
              to="/cars"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-blue-400 hover:text-blue-300"
            >
              <span>View all cars</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          {featuredVehicles.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-800 bg-slate-900/40 p-10 text-center text-sm text-slate-400">
              No vehicles seeded yet. Seed the fleet or add vehicles from the Admin Fleet dashboard.
            </div>
          ) : (
            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
              {featuredVehicles.map((v) => (
                <VehicleCard key={v.id} vehicle={v} showFavourite={false} />
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
