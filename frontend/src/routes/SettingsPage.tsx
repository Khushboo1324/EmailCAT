import { useQuery } from "@tanstack/react-query";

import { fetchOAuthConfig } from "../lib/api";
import { beginOAuthFlow } from "../lib/oauth";

export function SettingsPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["auth", "config"],
    queryFn: fetchOAuthConfig,
    staleTime: 5 * 60 * 1000
  });

  const configured = data?.configured ?? false;
  const stateReady = Boolean(data?.state && data?.stateSignature);

  return (
    <section className="flex flex-col gap-6">
      <header>
        <h1 className="text-2xl font-bold text-neutral-900">Settings</h1>
        <p className="text-sm text-neutral-600">
          Manage Gmail connections, notification preferences, and privacy
          controls.
        </p>
      </header>

      <div className="grid gap-4">
        <div className="rounded-xl border border-neutral-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-neutral-900">
            Gmail Account
          </h2>
          <p className="mt-1 text-sm text-neutral-600">
            Connect your Google account to let EmailCAT read incoming messages
            and generate reply suggestions.
          </p>

          {isError && (
            <div className="mt-4 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
              Failed to load OAuth configuration from the backend.
            </div>
          )}

          <div className="mt-5 flex items-center gap-3">
            <button
              type="button"
              className="inline-flex items-center justify-center rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
              disabled={!configured || isLoading || !stateReady}
              onClick={() => {
                if (data) {
                  try {
                    beginOAuthFlow(data);
                  } catch (err) {
                    console.error("Failed to initiate OAuth flow", err);
                  }
                }
              }}
            >
              {isLoading ? "Loading…" : "Connect Google"}
            </button>
            <span className="text-xs text-neutral-500">
              We request read-only access and offline refresh tokens.
            </span>
          </div>
          {configured && !stateReady && !isLoading && !isError && (
            <div className="mt-4 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-800">
              Unable to generate a secure OAuth state token. Refresh the page
              and try again.
            </div>
          )}
          {!configured && !isLoading && !isError && (
            <div className="mt-4 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-800">
              OAuth is not fully configured. Update `EMAILCAT_GOOGLE_CLIENT_ID`,
              `EMAILCAT_GOOGLE_CLIENT_SECRET`, and `EMAILCAT_GOOGLE_REDIRECT_URI`
              in your environment to enable sign-in.
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
