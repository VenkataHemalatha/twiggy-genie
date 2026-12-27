import { useState } from "react";
import type { FormEvent } from "react";

import {
  LogIn,
  UserPlus,
  Utensils,
} from "lucide-react";

import {
  getErrorMessage,
  login,
  register,
} from "../../api/account";

import { useAuthStore } from "./authStore";

import "../account/account.css";

export default function AuthPage() {
  const [mode, setMode] = useState<"login" | "register">(
    "login",
  );

  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const setSession = useAuthStore(
    (state) => state.setSession,
  );

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();

    setError("");
    setLoading(true);

    try {
      const response =
        mode === "register"
          ? await register({
              email,
              full_name: fullName,
              password,
            })
          : await login({
              email,
              password,
            });

      setSession(response);
      setPassword("");
    } catch (error) {
      setError(getErrorMessage(error));
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="tg-auth-page">
      <section className="tg-auth-card">
        <div className="tg-brand">
          <div className="tg-brand-icon">
            <Utensils size={26} />
          </div>

          <div>
            <h1>Twiggy Genie</h1>
            <p>Your personal food ordering assistant</p>
          </div>
        </div>

        <div className="tg-tabs">
          <button
            type="button"
            className={mode === "login" ? "active" : ""}
            onClick={() => {
              setMode("login");
              setError("");
            }}
            disabled={loading}
          >
            Sign in
          </button>

          <button
            type="button"
            className={mode === "register" ? "active" : ""}
            onClick={() => {
              setMode("register");
              setError("");
            }}
            disabled={loading}
          >
            Create account
          </button>
        </div>

        <h2>
          {mode === "login"
            ? "Welcome back"
            : "Create your account"}
        </h2>

        <form
          className="tg-form"
          onSubmit={handleSubmit}
        >
          {mode === "register" && (
            <label>
              Full name
              <input
                value={fullName}
                onChange={(event) =>
                  setFullName(event.target.value)
                }
                autoComplete="name"
                minLength={2}
                maxLength={150}
                required
              />
            </label>
          )}

          <label>
            Email address
            <input
              type="email"
              value={email}
              onChange={(event) =>
                setEmail(event.target.value)
              }
              autoComplete="email"
              maxLength={254}
              required
            />
          </label>

          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(event) =>
                setPassword(event.target.value)
              }
              autoComplete={
                mode === "login"
                  ? "current-password"
                  : "new-password"
              }
              minLength={mode === "register" ? 8 : 1}
              maxLength={128}
              required
            />
          </label>

          {error && (
            <div className="tg-error" role="alert">
              {error}
            </div>
          )}

          <button
            className="tg-primary"
            type="submit"
            disabled={loading}
          >
            {mode === "login" ? (
              <LogIn size={18} />
            ) : (
              <UserPlus size={18} />
            )}

            {loading
              ? "Please wait..."
              : mode === "login"
                ? "Sign in"
                : "Create account"}
          </button>
        </form>
      </section>
    </main>
  );
}