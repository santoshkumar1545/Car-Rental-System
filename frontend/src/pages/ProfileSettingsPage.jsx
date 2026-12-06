import { useState } from "react";
import { Award, CheckCircle2, MailWarning, ShieldAlert } from "lucide-react";
import Navbar from "../components/Navbar";
import ProfileForm from "../components/ProfileForm";
import { useAuth } from "../context/AuthContext";
import { resendVerificationEmail } from "../services/authService";

export default function ProfileSettingsPage() {
  const { user, profile, saveProfile } = useAuth();
  const [resendNotice, setResendNotice] = useState("");

  const handleResend = async () => {
    if (!user?.email) return;
    const res = await resendVerificationEmail(user.email);
    setResendNotice(res.message);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="mb-8 grid gap-4 sm:grid-cols-3">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Email Verification
            </p>
            <div className="mt-2 flex items-center gap-2">
              {user?.is_email_verified ? (
                <>
                  <CheckCircle2 className="h-5 w-5 text-emerald-400" />
                  <span className="text-sm font-semibold text-emerald-300">Verified</span>
                </>
              ) : (
                <>
                  <MailWarning className="h-5 w-5 text-amber-400" />
                  <span className="text-sm font-semibold text-amber-300">Pending Verification</span>
                </>
              )}
            </div>
            {!user?.is_email_verified && (
              <button
                type="button"
                onClick={handleResend}
                className="mt-3 text-xs font-semibold text-blue-400 hover:text-blue-300"
              >
                Resend verification link
              </button>
            )}
            {resendNotice && <p className="mt-2 text-xs text-slate-300">{resendNotice}</p>}
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Licence Verification
            </p>
            <div className="mt-2 flex items-center gap-2">
              {profile?.is_licence_verified ? (
                <>
                  <CheckCircle2 className="h-5 w-5 text-emerald-400" />
                  <span className="text-sm font-semibold text-emerald-300">Admin Verified</span>
                </>
              ) : (
                <>
                  <ShieldAlert className="h-5 w-5 text-slate-400" />
                  <span className="text-sm font-semibold text-slate-300">Awaiting Review</span>
                </>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Loyalty Status
            </p>
            <div className="mt-2 flex items-center gap-2">
              <Award className="h-5 w-5 text-amber-400" />
              <span className="text-sm font-semibold text-white">
                {profile?.loyalty_tier || "Silver"} • {profile?.total_loyalty_points ?? 0} pts
              </span>
            </div>
            {user?.referral_code && (
              <p className="mt-2 text-xs text-slate-400">
                Referral Code: <span className="font-mono text-slate-200">{user.referral_code}</span>
              </p>
            )}
          </div>
        </div>

        <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-6 shadow-2xl sm:p-10">
          <h1 className="text-2xl font-bold text-white">Profile Settings</h1>
          <p className="mt-1 mb-6 text-sm text-slate-400">
            Keep your contact information, driving licence, and rental preferences up to date.
          </p>

          <ProfileForm
            user={user}
            profile={profile}
            onSave={saveProfile}
            submitLabel="Update Profile"
          />
        </div>
      </main>
    </div>
  );
}
