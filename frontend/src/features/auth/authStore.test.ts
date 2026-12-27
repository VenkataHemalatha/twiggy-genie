import {
  afterEach,
  describe,
  expect,
  it,
} from "vitest";

import { useAuthStore } from "./authStore";

import type {
  TokenResponse,
} from "../../types/account";

const session: TokenResponse = {
  access_token: "test-access-token",
  token_type: "bearer",
  expires_in: 3600,

  user: {
    id: "test-user-id",
    email: "test@example.test",
    full_name: "Test User",
    is_active: true,
    is_eval_user: false,
    created_at: "2026-12-27T00:00:00Z",
  },
};

afterEach(() => {
  useAuthStore.getState().clearSession();
});

describe("Authentication store", () => {
  it("starts without an authenticated session", () => {
    expect(useAuthStore.getState().token).toBeNull();
    expect(useAuthStore.getState().user).toBeNull();
  });

  it("stores the authenticated session", () => {
    useAuthStore.getState().setSession(session);

    expect(useAuthStore.getState().token).toBe(
      session.access_token,
    );

    expect(useAuthStore.getState().user).toEqual(
      session.user,
    );
  });

  it("clears credentials on logout", () => {
    useAuthStore.getState().setSession(session);
    useAuthStore.getState().clearSession();

    expect(useAuthStore.getState().token).toBeNull();
    expect(useAuthStore.getState().user).toBeNull();
  });

  it("replaces the previous account session", () => {
    useAuthStore.getState().setSession(session);

    useAuthStore.getState().setSession({
      ...session,
      access_token: "second-token",
      user: {
        ...session.user,
        id: "second-user",
      },
    });

    expect(useAuthStore.getState().token).toBe(
      "second-token",
    );

    expect(useAuthStore.getState().user?.id).toBe(
      "second-user",
    );
  });
});