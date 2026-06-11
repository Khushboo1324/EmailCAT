import { create } from "zustand";

import type { AuthUser } from "../lib/api";

interface AuthState {
  isAuthenticated: boolean;
  user: AuthUser | null;
  hydrated: boolean;
  login: (user: AuthUser) => void;
  logout: () => void;
  setHydrated: (value?: boolean) => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  isAuthenticated: false,
  user: null,
  hydrated: false,
  login: (user) =>
    set({
      isAuthenticated: true,
      user,
      hydrated: true
    }),
  logout: () =>
    set({
      isAuthenticated: false,
      user: null,
      hydrated: true
    }),
  setHydrated: (value = true) =>
    set((state) => ({
      hydrated: value,
      isAuthenticated: state.isAuthenticated,
      user: state.user
    }))
}));
