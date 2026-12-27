import { useState } from "react";
import type { ReactNode } from "react";

import {
  LogOut,
  UserCircle,
  Utensils,
} from "lucide-react";

import {
  getErrorMessage,
  logout,
} from "../../api/account";

import AuthPage from "../auth/AuthPage";
import { useAuthStore } from "../auth/authStore";

import AddressManager from "./AddressManager";
import PreferencesForm from "./PreferencesForm";

import "./account.css";

interface AccountPageProps {
  children?: ReactNode;
}

export default function AccountPage({
  children,
}: AccountPageProps) {
  const user = useAuthStore((state) => state.user);

  const clearSession = useAuthStore(
    (state) => state.clearSession,
  );

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleLogout() {
    setBusy(true);
    setError("");

    try {
      await logout();
      clearSession();
    } catch (error) {
      setError(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  if (!user) {
    return <AuthPage />;
  }

  return (
    <main className="tg-account-page">
      <header className="tg-account-header">
        <div className="tg-brand">
          <div className="tg-brand-icon">
            <Utensils size={24} />
          </div>

          <div>
            <h1>Twiggy Genie</h1>
            <p>Account and preferences</p>
          </div>
        </div>

        <button
          className="tg-secondary"
          onClick={handleLogout}
          disabled={busy}
        >
          <LogOut size={17} />
          {busy ? "Signing out..." : "Sign out"}
        </button>
      </header>

      {error && (
        <div className="tg-error" role="alert">
          {error}
        </div>
      )}

      <section className="tg-panel tg-user-summary">
        <UserCircle size={44} />

        <div>
          <h2>{user.full_name}</h2>
          <p className="tg-muted">{user.email}</p>
        </div>
      </section>

      <div
        className="tg-account-grid"
        key={user.id}
      >
        <PreferencesForm />
        <AddressManager />
      </div>

      {children && (
        <section className="tg-existing-dashboard">
          {children}
        </section>
      )}
    </main>
  );
}