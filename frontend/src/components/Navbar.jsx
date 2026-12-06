import {
  CarFront,
  LogOut,
  Moon,
  Scale,
  ShieldCheck,
  Sun,
  UserCheck,
  UserCircle2,
  Wrench,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useComparison } from "../context/ComparisonContext";
import { useTheme } from "../context/ThemeContext";

export default function Navbar() {
  const { user, isAuthenticated, logout } = useAuth();
  const { compareItems } = useComparison();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-slate-950/85 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
        <div className="flex items-center gap-6">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 shadow-lg shadow-blue-500/20">
              <CarFront className="h-5 w-5 text-white" />
            </div>
            <div>
              <span className="text-lg font-bold tracking-tight text-white">
                Drive<span className="text-blue-400">Ease</span>
              </span>
              <p className="hidden text-xs text-slate-400 sm:block">
                Smart Car Rental Platform
              </p>
            </div>
          </Link>

          <Link
            to="/cars"
            className="hidden text-sm font-medium text-slate-300 transition hover:text-white sm:inline-block"
          >
            Browse Cars
          </Link>

          <Link
            to="/compare"
            className="hidden items-center gap-1.5 text-sm font-medium text-slate-300 transition hover:text-white sm:inline-flex"
          >
            <Scale className="h-4 w-4 text-blue-400" />
            Compare
            {compareItems.length > 0 && (
              <span className="rounded-full bg-blue-600 px-1.5 py-0.5 text-[10px] font-bold text-white">
                {compareItems.length}
              </span>
            )}
          </Link>

          <Link
            to="/trip-calculator"
            className="hidden text-sm font-medium text-slate-300 transition hover:text-white md:inline-block"
          >
            Trip Calculator
          </Link>

          <Link
            to="/recommendations"
            className="hidden text-sm font-medium text-slate-300 transition hover:text-white md:inline-block"
          >
            AI Picks
          </Link>

          {isAuthenticated && (
            <>
              <Link
                to="/dashboard"
                className="hidden text-sm font-medium text-slate-300 transition hover:text-white sm:inline-block"
              >
                Dashboard
              </Link>
              <Link
                to="/bookings"
                className="hidden text-sm font-medium text-slate-300 transition hover:text-white sm:inline-block"
              >
                My Bookings
              </Link>
              <Link
                to="/rewards-support"
                className="hidden text-sm font-medium text-slate-300 transition hover:text-white lg:inline-block"
              >
                Rewards & Support
              </Link>
            </>
          )}

          {user?.role === "admin" && (
            <>
              <Link
                to="/admin"
                className="hidden items-center gap-1.5 text-sm font-medium text-indigo-300 transition hover:text-indigo-200 sm:inline-flex"
              >
                Admin
              </Link>
              <Link
                to="/admin/vehicles"
                className="hidden items-center gap-1.5 text-sm font-medium text-indigo-300 transition hover:text-indigo-200 sm:inline-flex"
              >
                <Wrench className="h-4 w-4" />
                Fleet
              </Link>
              <Link
                to="/admin/bookings"
                className="hidden items-center gap-1.5 text-sm font-medium text-indigo-300 transition hover:text-indigo-200 sm:inline-flex"
              >
                Bookings
              </Link>
              <Link
                to="/admin/pricing"
                className="hidden items-center gap-1.5 text-sm font-medium text-indigo-300 transition hover:text-indigo-200 lg:inline-flex"
              >
                Pricing
              </Link>
              <Link
                to="/admin/analytics"
                className="hidden items-center gap-1.5 text-sm font-medium text-indigo-300 transition hover:text-indigo-200 lg:inline-flex"
              >
                Analytics
              </Link>
            </>
          )}
        </div>

        <nav className="flex items-center gap-3">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
            title={isDark ? "Switch to light mode" : "Switch to dark mode"}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs font-semibold text-slate-200 transition hover:border-blue-500/50 hover:text-white"
          >
            {isDark ? (
              <>
                <Sun className="h-4 w-4 text-amber-400" />
                <span className="hidden sm:inline">Light</span>
              </>
            ) : (
              <>
                <Moon className="h-4 w-4 text-blue-400" />
                <span className="hidden sm:inline">Dark</span>
              </>
            )}
          </button>

          {!isAuthenticated ? (
            <>
              <Link
                to="/login"
                className="rounded-xl px-4 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-900 hover:text-white"
              >
                Sign In
              </Link>
              <Link
                to="/register"
                className="rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-blue-500"
              >
                Get Started
              </Link>
            </>
          ) : (
            <>
              {!user.is_profile_completed && (
                <Link
                  to="/complete-profile"
                  className="hidden items-center gap-1.5 rounded-full border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-300 sm:inline-flex"
                >
                  <UserCheck className="h-3.5 w-3.5" />
                  Complete Profile
                </Link>
              )}

              <Link
                to="/profile"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-900 px-3.5 py-2 text-sm font-medium text-slate-200 transition hover:border-blue-500/50 hover:text-white"
              >
                <UserCircle2 className="h-4 w-4 text-blue-400" />
                <span className="max-w-[140px] truncate">{user.full_name}</span>
                {user.role === "admin" && (
                  <span className="inline-flex items-center gap-1 rounded-md bg-indigo-500/20 px-1.5 py-0.5 text-[10px] font-bold uppercase text-indigo-300">
                    <ShieldCheck className="h-3 w-3" />
                    Admin
                  </span>
                )}
              </Link>

              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-800 bg-slate-900/70 px-3 py-2 text-sm font-medium text-slate-300 transition hover:border-rose-500/40 hover:text-rose-300"
              >
                <LogOut className="h-4 w-4" />
                <span className="hidden sm:inline">Logout</span>
              </button>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
