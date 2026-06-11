import type { OAuthConfig } from "./api";

export const OAUTH_STATE_STORAGE_KEY = "emailcat.oauth.state";
export const OAUTH_STATE_SIGNATURE_STORAGE_KEY =
  "emailcat.oauth.stateSignature";

export function buildGoogleAuthUrl({
  clientId,
  redirectUri,
  scopes,
  state
}: {
  clientId: string;
  redirectUri: string;
  scopes: string[];
  state: string;
}) {
  const params = new URLSearchParams({
    client_id: clientId,
    redirect_uri: redirectUri,
    response_type: "code",
    access_type: "offline",
    prompt: "consent",
    include_granted_scopes: "true",
    scope: scopes.join(" "),
    state
  });

  return `https://accounts.google.com/o/oauth2/v2/auth?${params.toString()}`;
}

export function beginOAuthFlow(config: OAuthConfig) {
  if (
    typeof window === "undefined" ||
    typeof window.sessionStorage === "undefined"
  ) {
    throw new Error("OAuth flow requires a browser environment.");
  }

  if (!config.state || !config.stateSignature) {
    throw new Error("OAuth configuration is missing state parameters.");
  }

  window.sessionStorage.setItem(OAUTH_STATE_STORAGE_KEY, config.state);
  window.sessionStorage.setItem(
    OAUTH_STATE_SIGNATURE_STORAGE_KEY,
    config.stateSignature
  );
  const url = buildGoogleAuthUrl({
    clientId: config.clientId,
    redirectUri: config.redirectUri,
    scopes: config.scopes,
    state: config.state
  });

  window.location.href = url;
}
