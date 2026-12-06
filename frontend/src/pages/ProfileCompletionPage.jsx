import { ShieldCheck } from "lucide-react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import ProfileForm from "../components/ProfileForm";
import { useAuth } from "../context/AuthContext";

export default function ProfileCompletionPage() {
  const { user, profile, saveProfile } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-6 shadow-2xl sm:p-10">
          <div className="mb-8 flex items-start gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-blue-500/15 text-blue-400">
              <ShieldCheck className="h-6 w-6" />
            </div>
            <div>
              <span className="text-xs font-semibold uppercase tracking-wider text-blue-400">
                Step 2 of 2 • Onboarding
              </span>
              <h1 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
                Complete Your Driver Profile
              </h1>
              <p className="mt-1 text-sm text-slate-400">
                Provide your driving licence and vehicle preferences so DriveEase can personalize
                recommendations and speed up future bookings.
              </p>
            </div>
          </div>

          <ProfileForm
            user={user}
            profile={profile}
            onSave={saveProfile}
            submitLabel="Complete Profile & Continue"
            onSuccessRedirect={() => navigate("/dashboard", { replace: true })}
          />
        </div>
      </main>
    </div>
  );
}
