import { Link, NavLink, useNavigate } from "react-router-dom";
import clsx from "clsx";
import { useMutation } from "@tanstack/react-query";

import { signOut } from "../../lib/api";
import { useAuthStore } from "../../stores/auth";

const navItems = [
  { to: "/inbox", label: "Inbox", requiresAuth: true },
  { to: "/settings", label: "Settings", requiresAuth: true }
];

export function TopBar() {
  const navigate = useNavigate();
  const { isAuthenticated, user, logout } = useAuthStore((state) => ({
    isAuthenticated: state.isAuthenticated,
    user: state.user,
    logout: state.logout
  }));
  const logoutMutation = useMutation({
    mutationFn: signOut
  });
  const visibleNavItems = navItems.filter(
    (item) => !item.requiresAuth || isAuthenticated
  );

  return (
    <header className="border-b border-neutral-300 bg-white/70 backdrop-blur">
      <div className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-4">
        <Link to="/" className="text-lg font-semibold text-primary">
          EmailCAT
        </Link>
        <nav className="flex items-center gap-4 text-sm font-medium text-neutral-700">
          {visibleNavItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                clsx(
                  "rounded-full px-3 py-1 transition-colors",
                  isActive
                    ? "bg-primary text-primary-foreground"
                    : "hover:bg-neutral-200"
                )
              }
            >
              {item.label}
            </NavLink>
          ))}
          {!isAuthenticated ? (
            <NavLink
              to="/login"
              className={({ isActive }) =>
                clsx(
                  "rounded-full px-3 py-1 transition-colors",
                  isActive
                    ? "bg-primary text-primary-foreground"
                    : "bg-neutral-900 text-white hover:bg-neutral-700"
                )
              }
            >
              Login
            </NavLink>
          ) : (
            <div className="flex items-center gap-3">
              {user?.pictureUrl ? (
                <img
                  src={user.pictureUrl}
                  alt={user.displayName ?? user.email}
                  className="h-8 w-8 rounded-full object-cover"
                  referrerPolicy="no-referrer"
                />
              ) : (
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-neutral-200 text-xs font-semibold uppercase text-neutral-600">
                  {user?.email ? user.email.charAt(0).toUpperCase() : "?"}
                </div>
              )}
              <span className="hidden max-w-[12rem] truncate text-xs text-neutral-500 sm:block">
                {user?.email}
              </span>
              <button
                type="button"
                className="rounded-full bg-neutral-900 px-3 py-1 text-white transition hover:bg-neutral-700 disabled:opacity-60"
                disabled={logoutMutation.isPending}
                onClick={async () => {
                  try {
                    await logoutMutation.mutateAsync();
                  } catch (err) {
                    console.error("Failed to log out", err);
                  } finally {
                    logout();
                    navigate("/login", { replace: true });
                  }
                }}
              >
                Logout
              </button>
            </div>
          )}
        </nav>
      </div>
    </header>
  );
}
