import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import { Save, ShieldCheck } from "lucide-react";

import {
  getAllergens,
  getErrorMessage,
  getPreferences,
  updatePreferences,
} from "../../api/account";

import {
  CITIES,
  DIETS,
} from "../../types/account";

import type {
  Allergen,
  City,
  Diet,
  PreferenceInput,
} from "../../types/account";

export default function PreferencesForm() {
  const [preferences, setPreferences] =
    useState<PreferenceInput | null>(null);

  const [allergens, setAllergens] =
    useState<Allergen[]>([]);

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;

    Promise.all([
      getPreferences(),
      getAllergens(),
    ])
      .then(([profile, catalogue]) => {
        if (!active) return;

        setPreferences({
          diet: profile.diet,
          city: profile.city,
          default_budget: profile.default_budget,
          allergens: profile.allergens,
        });

        setAllergens(catalogue);
      })
      .catch((error) => {
        if (active) {
          setError(getErrorMessage(error));
        }
      });

    return () => {
      active = false;
    };
  }, []);

  function toggleAllergen(code: string) {
    setPreferences((previous) => {
      if (!previous) return previous;

      return {
        ...previous,
        allergens: previous.allergens.includes(code)
          ? previous.allergens.filter(
              (item) => item !== code,
            )
          : [...previous.allergens, code],
      };
    });
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();

    if (!preferences) return;

    setSaving(true);
    setError("");
    setMessage("");

    try {
      const result = await updatePreferences(
        preferences,
      );

      setPreferences({
        diet: result.diet,
        city: result.city,
        default_budget: result.default_budget,
        allergens: result.allergens,
      });

      setMessage("Preferences saved successfully.");
    } catch (error) {
      setError(getErrorMessage(error));
    } finally {
      setSaving(false);
    }
  }

  if (!preferences) {
    return (
      <section className="tg-panel">
        <h2>Food preferences</h2>
        {error ? (
          <p className="tg-error">{error}</p>
        ) : (
          <p>Loading preferences...</p>
        )}
      </section>
    );
  }

  return (
    <section className="tg-panel">
      <h2>Food preferences</h2>

      <p className="tg-muted">
        Review your diet, city, budget and allergen restrictions
        before placing an order.
      </p>

      <form
        className="tg-form"
        onSubmit={handleSubmit}
      >
        <label>
          Dietary preference

          <select
            value={preferences.diet}
            onChange={(event) =>
              setPreferences({
                ...preferences,
                diet: event.target.value as Diet,
              })
            }
          >
            {DIETS.map((diet) => (
              <option
                key={diet.value}
                value={diet.value}
              >
                {diet.label}
              </option>
            ))}
          </select>
        </label>

        <label>
          City

          <select
            value={preferences.city}
            onChange={(event) =>
              setPreferences({
                ...preferences,
                city: event.target.value as City,
              })
            }
          >
            {CITIES.map((city) => (
              <option key={city}>{city}</option>
            ))}
          </select>
        </label>

        <label>
          Default budget (₹)

          <input
            type="number"
            min="0.01"
            max="99999999.99"
            step="0.01"
            value={preferences.default_budget}
            onChange={(event) =>
              setPreferences({
                ...preferences,
                default_budget: event.target.value,
              })
            }
            required
          />
        </label>

        <fieldset className="tg-fieldset">
          <legend>Allergen restrictions</legend>

          <div className="tg-allergens">
            {allergens.map((allergen) => (
              <label
                className="tg-check"
                key={allergen.code}
              >
                <input
                  type="checkbox"
                  checked={preferences.allergens.includes(
                    allergen.code,
                  )}
                  onChange={() =>
                    toggleAllergen(allergen.code)
                  }
                />

                {allergen.display_name}
              </label>
            ))}
          </div>
        </fieldset>

        <div className="tg-safety-note">
          <ShieldCheck size={20} />

          <span>
            Restrictions are based on the available menu
            data. They cannot guarantee the absence of
            cross-contamination.
          </span>
        </div>

        {error && (
          <div className="tg-error" role="alert">
            {error}
          </div>
        )}

        {message && (
          <div className="tg-success" role="status">
            {message}
          </div>
        )}

        <button
          className="tg-primary"
          disabled={saving}
          type="submit"
        >
          <Save size={18} />

          {saving
            ? "Saving..."
            : "Save preferences"}
        </button>
      </form>
    </section>
  );
}