import { create } from "zustand";
import type {
  TokenResponse,
  User,
} from "../../types/account";

interface AuthState {
  token: string | null;
  user: User | null;

  setSession: (response: TokenResponse) => void;
  setUser: (user: User) => void;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: null,
  user: null,

  setSession: (response) =>
    set({
      token: response.access_token,
      user: response.user,
    }),

  setUser: (user) => set({ user }),

  clearSession: () =>
    set({
      token: null,
      user: null,
    }),
}));