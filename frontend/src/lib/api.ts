import axios from "axios";

import type { EmailMessage } from "../types/email";

export const apiClient = axios.create({
  baseURL: "/api",
  timeout: 10_000
});

export interface OAuthConfig {
  clientId: string;
  redirectUri: string;
  scopes: string[];
  configured: boolean;
  state: string | null;
  stateSignature: string | null;
}

export async function fetchOAuthConfig(): Promise<OAuthConfig> {
  const { data } = await apiClient.get<OAuthConfig>("/auth/config");
  return data;
}

export interface AuthUser {
  id: string;
  email: string;
  displayName?: string | null;
  pictureUrl?: string | null;
  locale?: string | null;
}

export interface OAuthExchangePayload {
  code: string;
  state: string;
  stateSignature: string;
}

export interface OAuthExchangeResponse {
  status: string;
  message: string;
  user: AuthUser;
  tokens: {
    expiresAt: string | null;
  };
}

export async function exchangeOAuthCode(
  payload: OAuthExchangePayload
): Promise<OAuthExchangeResponse> {
  const { data } = await apiClient.post<OAuthExchangeResponse>(
    "/auth/callback",
    payload
  );
  return data;
}

export interface InboxSnapshot {
  messages: EmailMessage[];
  syncing: boolean;
  lastSyncedAt: string | null;
}

export async function fetchInboxSnapshot(): Promise<InboxSnapshot> {
  const { data } = await apiClient.get<InboxSnapshot>("/messages/snapshot");
  return data;
}

export interface CurrentUserResponse {
  user: AuthUser;
}

export async function fetchCurrentUser(): Promise<CurrentUserResponse> {
  const { data } = await apiClient.get<CurrentUserResponse>("/auth/me");
  return data;
}

export async function signOut(): Promise<void> {
  await apiClient.post("/auth/logout");
}
