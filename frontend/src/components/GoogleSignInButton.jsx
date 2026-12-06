import { useEffect, useRef, useState } from "react";
import { useTheme } from "../context/ThemeContext";
import { fetchGoogleAuthConfig } from "../services/authService";

function GoogleLogoIcon() {
  return (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
      <path
        fill="#EA4335"
        d="M12 10.2v3.9h5.4c-.2 1.3-1.5 3.9-5.4 3.9-3.3 0-6-2.7-6-6s2.7-6 6-6c1.9 0 3.1.8 3.8 1.5l2.6-2.5C16.8 3.5 14.6 2.6 12 2.6 6.8 2.6 2.6 6.8 2.6 12s4.2 9.4 9.4 9.4c5.4 0 9-3.8 9-9.1 0-.6-.1-1.1-.2-1.6H12z"
      />
      <path
        fill="#34A853"
        d="M3.7 7.6l3.2 2.3C7.8 7.6 9.7 6 12 6c1.9 0 3.1.8 3.8 1.5l2.6-2.5C16.8 3.5 14.6 2.6 12 2.6 8.3 2.6 5.2 4.7 3.7 7.6z"
      />
      <path
        fill="#FBBC05"
        d="M12 21.4c2.5 0 4.7-.8 6.3-2.3l-2.9-2.4c-.8.6-1.9 1-3.4 1-3.8 0-5.1-2.5-5.4-3.8l-3.2 2.5c1.5 3 4.6 5 8.6 5z"
      />
      <path
        fill="#4285F4"
        d="M21 12.3c0-.6-.1-1.1-.2-1.6H12v3.9h5.4c-.3 1.2-1 2.2-2 2.9l2.9 2.4c1.7-1.6 2.7-3.9 2.7-7.6z"
      />
    </svg>
  );
}

export default function GoogleSignInButton({ onSuccess, onError }) {
  const { isDark } = useTheme();
  const buttonRef = useRef(null);
  const onSuccessRef = useRef(onSuccess);
  const onErrorRef = useRef(onError);
  const envClientId = (import.meta.env.VITE_GOOGLE_CLIENT_ID || "").trim();

  const [clientId, setClientId] = useState(envClientId);
  const [checkingConfig, setCheckingConfig] = useState(!envClientId);
  const [showSetupHelp, setShowSetupHelp] = useState(false);

  onSuccessRef.current = onSuccess;
  onErrorRef.current = onError;

  useEffect(() => {
    if (envClientId) {
      setClientId(envClientId);
      setCheckingConfig(false);
      return;
    }
    let active = true;
    fetchGoogleAuthConfig()
      .then((res) => {
        if (!active) return;
        const serverClientId = res?.data?.client_id?.trim() || "";
        setClientId(serverClientId);
      })
      .catch(() => {
        // Leave clientId empty and show local setup helper
      })
      .finally(() => {
        if (active) setCheckingConfig(false);
      });
    return () => {
      active = false;
    };
  }, [envClientId]);

  useEffect(() => {
    if (!clientId || !buttonRef.current) return;

    const initGoogle = () => {
      if (!window.google?.accounts?.id || !buttonRef.current) return;
      buttonRef.current.innerHTML = "";
      window.google.accounts.id.initialize({
        client_id: clientId,
        callback: (response) => {
          if (response?.credential) {
            onSuccessRef.current?.(response.credential);
          } else {
            onErrorRef.current?.("Google did not return a valid credential.");
          }
        },
      });
      window.google.accounts.id.renderButton(buttonRef.current, {
        theme: isDark ? "filled_black" : "outline",
        size: "large",
        width: 360,
        shape: "pill",
        text: "continue_with",
      });
    };

    if (window.google?.accounts?.id) {
      initGoogle();
      return;
    }

    const existingScript = document.querySelector(
      'script[src="https://accounts.google.com/gsi/client"]'
    );
    if (existingScript) {
      existingScript.addEventListener("load", initGoogle);
      return () => existingScript.removeEventListener("load", initGoogle);
    }

    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    script.addEventListener("load", initGoogle);
    document.body.appendChild(script);
    return () => script.removeEventListener("load", initGoogle);
  }, [clientId, isDark]);

  if (clientId) {
    return <div ref={buttonRef} className="flex min-h-[44px] justify-center" />;
  }

  return (
    <div className="space-y-2.5">
      <button
        type="button"
        disabled={checkingConfig}
        onClick={() => setShowSetupHelp((prev) => !prev)}
        className="inline-flex w-full items-center justify-center gap-2.5 rounded-full border border-slate-700 bg-slate-950 px-4 py-2.5 text-sm font-medium text-slate-200 transition hover:border-slate-500 hover:bg-slate-800/80 disabled:opacity-60"
      >
        <GoogleLogoIcon />
        <span>{checkingConfig ? "Checking Google Sign-In..." : "Continue with Google"}</span>
      </button>

      {showSetupHelp && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-3.5 py-3 text-xs leading-relaxed text-amber-200">
          <p className="font-semibold text-amber-100">
            Google OAuth Client ID required to enable live Google Sign-In
          </p>
          <p className="mt-1 text-amber-200/90">
            Add your Google Web Client ID as{" "}
            <code className="rounded bg-slate-950/70 px-1 py-0.5 text-amber-100">
              GOOGLE_CLIENT_ID
            </code>{" "}
            in <code className="text-amber-100">backend/.env</code> (and/or{" "}
            <code className="rounded bg-slate-950/70 px-1 py-0.5 text-amber-100">
              VITE_GOOGLE_CLIENT_ID
            </code>{" "}
            in <code className="text-amber-100">frontend/.env</code>), and allow origins{" "}
            <code className="text-amber-100">http://127.0.0.1:5173</code> and{" "}
            <code className="text-amber-100">http://localhost:5173</code> in Google Cloud Console.
          </p>
        </div>
      )}
    </div>
  );
}
