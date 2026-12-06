import { useState } from "react";
import { Loader2, UserPlus } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import GoogleSignInButton from "../components/GoogleSignInButton";
import Navbar from "../components/Navbar";
import { useAuth } from "../context/AuthContext";
import { extractApiError } from "../services/api";

export default function RegisterPage() {
  const { register, loginWithGoogle } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone_number: "",
    password: "",
    confirm_password: "",
    referral_code: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (form.password !== form.confirm_password) {
      setError("Passwords do not match.");
      return;
    }

    setSubmitting(true);
    try {
      await register({
        full_name: form.full_name,
        email: form.email,
        phone_number: form.phone_number,
        password: form.password,
        referral_code: form.referral_code.trim() || null,
      });
      navigate("/complete-profile", { replace: true });
    } catch (err) {
      setError(extractApiError(err, "Registration failed."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleGoogleSuccess = async (credential) => {
    setError("");
    try {
      const data = await loginWithGoogle(credential);
      navigate(data.user.is_profile_completed ? "/profile" : "/complete-profile", {
        replace: true,
      });
    } catch (err) {
      setError(extractApiError(err, "Google authentication failed."));
    }
  };

  const inputClass =
    "mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto flex max-w-lg flex-col px-4 py-12 sm:px-6">
        <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-8 shadow-2xl">
          <div className="mb-6">
            <h1 className="text-2xl font-bold text-white">Create your DriveEase account</h1>
            <p className="mt-1 text-sm text-slate-400">
              Start renting smart vehicles in minutes.
            </p>
          </div>

          {error && (
            <div className="mb-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Full Name
              </label>
              <input
                type="text"
                name="full_name"
                required
                placeholder="Aarav Sharma"
                value={form.full_name}
                onChange={handleChange}
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Email Address
              </label>
              <input
                type="email"
                name="email"
                required
                placeholder="aarav@example.com"
                value={form.email}
                onChange={handleChange}
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Phone Number
              </label>
              <input
                type="tel"
                name="phone_number"
                required
                placeholder="+919876543210"
                value={form.phone_number}
                onChange={handleChange}
                className={inputClass}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Password
                </label>
                <input
                  type="password"
                  name="password"
                  required
                  minLength={8}
                  placeholder="Min 8 chars + number"
                  value={form.password}
                  onChange={handleChange}
                  className={inputClass}
                />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Confirm Password
                </label>
                <input
                  type="password"
                  name="confirm_password"
                  required
                  value={form.confirm_password}
                  onChange={handleChange}
                  className={inputClass}
                />
              </div>
            </div>

            <div>
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Referral Code (Optional)
              </label>
              <input
                type="text"
                name="referral_code"
                placeholder="e.g. AARA12AB34"
                value={form.referral_code}
                onChange={handleChange}
                className={inputClass}
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-3 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:opacity-60"
            >
              {submitting ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <UserPlus className="h-4 w-4" />
              )}
              <span>{submitting ? "Creating account..." : "Create Account"}</span>
            </button>
          </form>

          <div className="my-6 flex items-center gap-3">
            <div className="h-px flex-1 bg-slate-800" />
            <span className="text-xs uppercase text-slate-500">or</span>
            <div className="h-px flex-1 bg-slate-800" />
          </div>

          <GoogleSignInButton onSuccess={handleGoogleSuccess} onError={setError} />

          <p className="mt-6 text-center text-sm text-slate-400">
            Already have an account?{" "}
            <Link to="/login" className="font-semibold text-blue-400 hover:text-blue-300">
              Sign in
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
