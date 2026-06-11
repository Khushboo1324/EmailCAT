import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";

import { AuthCallbackPage } from "./routes/AuthCallbackPage";
import { InboxPage } from "./routes/InboxPage";
import { LoginPage } from "./routes/LoginPage";
import { SettingsPage } from "./routes/SettingsPage";
import { TopBar } from "./components/layout/TopBar";
import { fetchCurrentUser, type CurrentUserResponse } from "./lib/api";
import { useAuthStore } from "./stores/auth";

function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-neutral-100 text-neutral-900">
      <TopBar />
      <main className="mx-auto w-full max-w-6xl flex-1 p-6">{children}</main>
    </div>
  );
}

function LoadingView({ message }: { message: string }) {
  return (
    <div className="flex min-h-[50vh] items-center justify-center text-sm text-neutral-600">
      {message}
    </div>
  );
}

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, hydrated } = useAuthStore((state) => ({
    isAuthenticated: state.isAuthenticated,
    hydrated: state.hydrated
  }));

  if (!hydrated) {
    return <LoadingView message="Checking authentication…" />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}

export default function App() {
  const { isAuthenticated, hydrated, login, logout, setHydrated } =
    useAuthStore((state) => ({
      isAuthenticated: state.isAuthenticated,
      hydrated: state.hydrated,
      login: state.login,
      logout: state.logout,
      setHydrated: state.setHydrated
    }));

  const authQuery = useQuery<CurrentUserResponse>({
    queryKey: ["auth", "me"],
    queryFn: fetchCurrentUser,
    enabled: !hydrated,
    retry: false
  });

  React.useEffect(() => {
    if (hydrated) {
      return;
    }

    if (authQuery.isSuccess && authQuery.data?.user) {
      login(authQuery.data.user);
      setHydrated(true);
      return;
    }

    if (authQuery.isFetched && (authQuery.isError || !authQuery.data?.user)) {
      logout();
      setHydrated(true);
    }
  }, [
    authQuery.data,
    authQuery.isError,
    authQuery.isFetched,
    authQuery.isSuccess,
    hydrated,
    login,
    logout,
    setHydrated
  ]);

  return (
    <Shell>
      <Routes>
        <Route
          path="/"
          element={
            hydrated ? (
              <Navigate
                to={isAuthenticated ? "/inbox" : "/login"}
                replace
              />
            ) : (
              <LoadingView message="Loading EmailCAT…" />
            )
          }
        />
        <Route
          path="/inbox"
          element={
            <ProtectedRoute>
              <InboxPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/settings"
          element={
            <ProtectedRoute>
              <SettingsPage />
            </ProtectedRoute>
          }
        />
        <Route path="/oauth/callback" element={<AuthCallbackPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="*" element={<Navigate to="/inbox" replace />} />
      </Routes>
    </Shell>
  );
}
