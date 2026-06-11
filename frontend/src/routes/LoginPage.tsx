import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";

import { fetchOAuthConfig } from "../lib/api";
import { beginOAuthFlow } from "../lib/oauth";
import { useAuthStore } from "../stores/auth";

export function LoginPage() {
  const navigate = useNavigate();
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const { data, isLoading, isError } = useQuery({
    queryKey: ["auth", "config"],
    queryFn: fetchOAuthConfig,
    staleTime: 5 * 60 * 1000
  });

  useEffect(() => {
    if (isAuthenticated) {
      navigate("/inbox", { replace: true });
    }
  }, [isAuthenticated, navigate]);

  const configured = data?.configured ?? false;
  const stateReady = Boolean(data?.state && data?.stateSignature);
  const disableLogin = !configured || isLoading || !stateReady;

  return (
    <section className="flex min-h-[60vh] flex-col items-center justify-center gap-6 text-center">
      <div className="max-w-md space-y-3">
        <h1 className="text-3xl font-bold text-neutral-900">Sign in</h1>
        <p className="text-sm text-neutral-600">
          Connect your Google account so EmailCAT can classify emails and draft
          suggested replies.
        </p>
      </div>

      <div className="flex flex-col items-center gap-3">
        <button
          type="button"
          className="inline-flex items-center justify-center rounded-full bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
          disabled={disableLogin}
          onClick={() => {
            if (!data) {
              return;
            }
            try {
              beginOAuthFlow(data);
            } catch (err) {
              console.error("Failed to initiate OAuth flow", err);
            }
          }}
        >
          {isLoading ? "Loading…" : "Sign in with Google"}
        </button>
        <p className="text-xs text-neutral-500">
          We redirect to Google for authentication and never see your password.
        </p>
      </div>

      {isError && (
        <div className="rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
          Failed to load OAuth configuration from the backend.
        </div>
      )}

      {configured && !stateReady && !isLoading && (
        <div className="max-w-md rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-800">
          Unable to generate a secure OAuth state token. Refresh the page and
          try connecting again.
        </div>
      )}

      {!configured && !isLoading && !isError && (
        <div className="max-w-md rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-800">
          OAuth is not fully configured. Update `EMAILCAT_GOOGLE_CLIENT_ID`,
          `EMAILCAT_GOOGLE_CLIENT_SECRET`, and
          `EMAILCAT_GOOGLE_REDIRECT_URI` in your environment to enable sign-in.
        </div>
      )}
    </section>
  );
}
