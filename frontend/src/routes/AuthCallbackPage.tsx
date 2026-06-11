import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";

import { exchangeOAuthCode } from "../lib/api";
import {
  OAUTH_STATE_SIGNATURE_STORAGE_KEY,
  OAUTH_STATE_STORAGE_KEY
} from "../lib/oauth";
import { useAuthStore } from "../stores/auth";

type Status = "idle" | "success" | "error" | "pending";

export function AuthCallbackPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const [status, setStatus] = useState<Status>("idle");
  const [message, setMessage] = useState<string | null>(null);
  const login = useAuthStore((state) => state.login);
  const queryClient = useQueryClient();

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const code = params.get("code");
    const state = params.get("state");
    const error = params.get("error");

    if (error) {
      setStatus("error");
      setMessage(
        params.get("error_description") ??
          "OAuth flow failed. Please try reconnecting."
      );
      return;
    }

    if (!code || !state) {
      setStatus("error");
      setMessage("Missing authorization code or state.");
      return;
    }

    const storage =
      typeof window !== "undefined" ? window.sessionStorage : undefined;
    const storedState = storage?.getItem(OAUTH_STATE_STORAGE_KEY);
    const storedSignature = storage?.getItem(
      OAUTH_STATE_SIGNATURE_STORAGE_KEY
    );

    if (!storedState || storedState !== state || !storedSignature) {
      setStatus("error");
      setMessage("OAuth state mismatch. Please restart the sign-in flow.");
      storage?.removeItem(OAUTH_STATE_STORAGE_KEY);
      storage?.removeItem(OAUTH_STATE_SIGNATURE_STORAGE_KEY);
      return;
    }

    let mounted = true;
    const run = async () => {
      setStatus("pending");
      try {
        const response = await exchangeOAuthCode({
          code,
          state,
          stateSignature: storedSignature
        });
        if (!mounted) return;
        setStatus("success");
        login(response.user);
        queryClient.setQueryData(["auth", "me"], { user: response.user });
        storage?.removeItem(OAUTH_STATE_STORAGE_KEY);
        storage?.removeItem(OAUTH_STATE_SIGNATURE_STORAGE_KEY);
        setMessage(
          typeof response?.message === "string"
            ? response.message
            : "Account connected. Redirecting to your inbox."
        );
        setTimeout(() => navigate("/inbox", { replace: true }), 1500);
      } catch (err) {
        console.error("OAuth exchange failed", err);
        if (!mounted) return;
        setStatus("error");
        setMessage("Failed to exchange authorization code.");
        storage?.removeItem(OAUTH_STATE_STORAGE_KEY);
        storage?.removeItem(OAUTH_STATE_SIGNATURE_STORAGE_KEY);
      }
    };

    void run();

    return () => {
      mounted = false;
    };
  }, [location.search, navigate]);

  return (
    <section className="flex min-h-[60vh] flex-col items-center justify-center gap-3 text-center">
      {status === "pending" && (
        <>
          <h1 className="text-xl font-semibold text-neutral-900">
            Connecting your account…
          </h1>
          <p className="text-sm text-neutral-600">
            We are exchanging the authorization code securely with Google.
          </p>
        </>
      )}
      {status === "success" && (
        <>
          <h1 className="text-xl font-semibold text-primary">
            Account connected!
          </h1>
          <p className="text-sm text-neutral-600">
            {message ?? "Redirecting you back to the inbox."}
          </p>
        </>
      )}
      {status === "error" && (
        <>
          <h1 className="text-xl font-semibold text-red-600">
            Connection failed
          </h1>
          <p className="text-sm text-neutral-600">
            {message ?? "Unable to connect your Google account."}
          </p>
          <button
            type="button"
            className="mt-3 inline-flex items-center justify-center rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground"
            onClick={() => navigate("/settings")}
          >
            Retry
          </button>
        </>
      )}
    </section>
  );
}
