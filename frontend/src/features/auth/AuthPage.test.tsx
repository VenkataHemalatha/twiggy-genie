// @vitest-environment jsdom

import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from "vitest";

import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";

import AuthPage from "./AuthPage";
import { useAuthStore } from "./authStore";

import {
  login,
  register,
} from "../../api/account";

vi.mock("../../api/account", () => ({
  login: vi.fn(),
  register: vi.fn(),
  getErrorMessage: () => "Authentication failed.",
}));

const response = {
  access_token: "test-token",
  token_type: "bearer",
  expires_in: 3600,
  user: {
    id: "test-user",
    email: "test@example.test",
    full_name: "Test User",
    is_active: true,
    is_eval_user: false,
    created_at: "2026-12-27T00:00:00Z",
  },
};

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
  useAuthStore.getState().clearSession();
});

describe("Authentication page", () => {
  it("renders the login form", () => {
    render(<AuthPage />);

    expect(
      screen.getByLabelText("Email address"),
    ).toBeTruthy();

    expect(
      screen.getByLabelText("Password"),
    ).toBeTruthy();
  });

  it("switches to registration", () => {
    render(<AuthPage />);

    fireEvent.click(
      screen.getByRole("button", {
        name: "Create account",
      }),
    );

    expect(
      screen.getByLabelText("Full name"),
    ).toBeTruthy();
  });

  it("authenticates an existing user", async () => {
    vi.mocked(login).mockResolvedValue(response);

    render(<AuthPage />);

    fireEvent.change(
      screen.getByLabelText("Email address"),
      {
        target: {
          value: "test@example.test",
        },
      },
    );

    fireEvent.change(
      screen.getByLabelText("Password"),
      {
        target: {
          value: "StrongPassword123!",
        },
      },
    );

    const password = screen.getByLabelText("Password");

    fireEvent.submit(password.closest("form")!);

    await waitFor(() => {
      expect(
        useAuthStore.getState().token,
      ).toBe("test-token");
    });
  });

  it("registers a new user", async () => {
    vi.mocked(register).mockResolvedValue(response);

    render(<AuthPage />);

    fireEvent.click(
      screen.getByRole("button", {
        name: "Create account",
      }),
    );

    fireEvent.change(
      screen.getByLabelText("Full name"),
      {
        target: {
          value: "Test User",
        },
      },
    );

    fireEvent.change(
      screen.getByLabelText("Email address"),
      {
        target: {
          value: "test@example.test",
        },
      },
    );

    fireEvent.change(
      screen.getByLabelText("Password"),
      {
        target: {
          value: "StrongPassword123!",
        },
      },
    );

    const password = screen.getByLabelText("Password");

    fireEvent.submit(password.closest("form")!);

    await waitFor(() => {
      expect(register).toHaveBeenCalled();
      expect(
        useAuthStore.getState().token,
      ).toBe("test-token");
    });
  });

  it("displays authentication errors", async () => {
    vi.mocked(login).mockRejectedValue(
      new Error("Unauthorized"),
    );

    render(<AuthPage />);

    const password = screen.getByLabelText("Password");

    fireEvent.submit(password.closest("form")!);

    await waitFor(() => {
      expect(
        screen.getByRole("alert").textContent,
      ).toContain("Authentication failed.");
    });
  });
});