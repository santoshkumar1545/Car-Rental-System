import { useEffect, useState } from "react";
import { CheckCircle2, Loader2, MailCheck } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import { useAuth } from "../context/AuthContext";
import { extractApiError } from "../services/api";
import { verifyEmailToken } from "../services/authService";

export default function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const initialToken = searchParams.get("token") || "";
  const { refreshProfile } = useAuth();

  const [token, setToken] = useState(initialToken);
  const [status, setStatus] = useState(initialToken ? "verifying" : "idle");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const runVerify = async (tokenValue) => {
    setStatus("verifying");
    setError("");
    try {
      const res = await verifyEmailToken(tokenValue);
      setStatus("verified");
      setMessage(res.message || "Email verified successfully.");
      await refreshProfile();
    } catch (err) {
      setStatus("error");
      setError(extractApiError(err, "Email verification failed."));
    }
  };

  useEffect(() => {
    if (initialToken) {
      runVerify(initialToken);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialToken]);

  const handleManualSubmit = (e) => {
    e.preventDefault();
    if (token.trim()) {
      runVerify(token.trim());
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto flex max-w-md flex-col px-4 py-14 sm:px-6">
        <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-8 shadow-2xl">
          <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-500/10 text-blue-400">
            <MailCheck className="h-6 w-6" />
          </div>
          <h1 className="text-2xl font-bold text-white">Email Verification</h1>

          {status === "verifying" && (
            <div className="mt-5 flex items-center gap-2 text-sm text-blue-300">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>Verifying your token...</span>
            </div>
          )}

          {status === "verified" && (
            <div className="mt-5 space-y-4">
              <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
                <CheckCircle2 className="h-4 w-4 shrink-0" />
                <span>{message}</span>
              </div>
              <Link
                to="/profile"
                className="inline-flex w-full items-center justify-center rounded-xl bg-blue-600 px-4 py-3 text-sm font-semibold text-white transition hover:bg-blue-500"
              >
                Go to Profile
              </Link>
            </div>
          )}

          {status !== "verified" && (
            <form onSubmit={handleManualSubmit} className="mt-5 space-y-4">
              {error && (
                <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
                  {error}
                </div>
              )}
              <div>
                <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Verification Token
                </label>
                <input
                  type="text"
                  required
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  placeholder="Paste verification token"
                  className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                />
              </div>
              <button
                type="submit"
                className="w-full rounded-xl bg-blue-600 px-4 py-3 text-sm font-semibold text-white transition hover:bg-blue-500"
              >
                Verify Email
              </button>
            </form>
          )}
        </div>
      </main>
    </div>
  );
}
