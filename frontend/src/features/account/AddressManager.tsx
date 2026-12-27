import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import {
  MapPin,
  Pencil,
  Plus,
  Trash2,
} from "lucide-react";

import {
  createAddress,
  deleteAddress,
  getAddresses,
  getErrorMessage,
  setDefaultAddress,
  updateAddress,
} from "../../api/account";

import { CITIES } from "../../types/account";

import type {
  Address,
  AddressInput,
  City,
} from "../../types/account";

const emptyAddress: AddressInput = {
  label: "Home",
  recipient_name: "",
  address_line1: "",
  address_line2: null,
  landmark: null,
  postal_code: null,
  city: "Bengaluru",
  latitude: "",
  longitude: "",
  is_default: false,
};

export default function AddressManager() {
  const [addresses, setAddresses] =
    useState<Address[]>([]);

  const [form, setForm] =
    useState<AddressInput>(emptyAddress);

  const [editingId, setEditingId] =
    useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    getAddresses()
      .then((result) => {
        if (active) setAddresses(result);
      })
      .catch((error) => {
        if (active) setError(getErrorMessage(error));
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  async function refresh() {
    setAddresses(await getAddresses());
  }

  function resetForm() {
    setEditingId(null);
    setForm({ ...emptyAddress });
    setShowForm(false);
  }

  function startEditing(address: Address) {
    setEditingId(address.id);

    setForm({
      label: address.label,
      recipient_name: address.recipient_name,
      address_line1: address.address_line1,
      address_line2: address.address_line2,
      landmark: address.landmark,
      postal_code: address.postal_code,
      city: address.city,
      latitude: address.latitude,
      longitude: address.longitude,
      is_default: address.is_default,
    });

    setShowForm(true);
    setError("");
  }

  async function save(event: FormEvent) {
    event.preventDefault();

    setBusy(true);
    setError("");

    try {
      if (editingId) {
        const payload = {
          label: form.label,
          recipient_name: form.recipient_name,
          address_line1: form.address_line1,
          address_line2: form.address_line2,
          landmark: form.landmark,
          postal_code: form.postal_code,
          city: form.city,
          latitude: form.latitude,
          longitude: form.longitude,
        };

        await updateAddress(
          editingId,
          payload,
        );
      } else {
        await createAddress(form);
      }

      await refresh();
      resetForm();
    } catch (error) {
      setError(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  async function makeDefault(id: string) {
    setBusy(true);
    setError("");

    try {
      await setDefaultAddress(id);
      await refresh();
    } catch (error) {
      setError(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: string) {
    if (!window.confirm("Delete this delivery address?")) {
      return;
    }

    setBusy(true);
    setError("");

    try {
      await deleteAddress(id);
      await refresh();

      if (editingId === id) {
        resetForm();
      }
    } catch (error) {
      setError(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  function setField<K extends keyof AddressInput>(
    key: K,
    value: AddressInput[K],
  ) {
    setForm((previous) => ({
      ...previous,
      [key]: value,
    }));
  }

  return (
    <section className="tg-panel">
      <div className="tg-panel-heading">
        <h2>Delivery addresses</h2>

        <button
          className="tg-secondary"
          disabled={busy}
          onClick={() => {
            resetForm();
            setShowForm(true);
          }}
        >
          <Plus size={16} />
          Add address
        </button>
      </div>

      {error && (
        <div className="tg-error" role="alert">
          {error}
        </div>
      )}

      {loading && <p>Loading addresses...</p>}

      {!loading && addresses.length === 0 && (
        <p className="tg-muted">
          Add a delivery address to prepare for food ordering.
        </p>
      )}

      <div className="tg-address-list">
        {addresses.map((address) => (
          <article
            className="tg-address"
            key={address.id}
          >
            <div className="tg-address-heading">
              <MapPin size={20} />

              <strong>{address.label}</strong>

              {address.is_default && (
                <span className="tg-default">
                  Default
                </span>
              )}
            </div>

            <p>{address.recipient_name}</p>
            <p>{address.address_line1}</p>

            {address.address_line2 && (
              <p>{address.address_line2}</p>
            )}

            {address.landmark && (
              <p>{address.landmark}</p>
            )}

            <p>
              {address.city}
              {address.postal_code
                ? ` - ${address.postal_code}`
                : ""}
            </p>

            <div className="tg-actions">
              <button
                className="tg-secondary"
                disabled={busy}
                onClick={() => startEditing(address)}
              >
                <Pencil size={15} />
                Edit
              </button>

              {!address.is_default && (
                <button
                  className="tg-secondary"
                  disabled={busy}
                  onClick={() =>
                    makeDefault(address.id)
                  }
                >
                  Set default
                </button>
              )}

              <button
                className="tg-danger"
                disabled={busy}
                onClick={() => remove(address.id)}
              >
                <Trash2 size={15} />
                Delete
              </button>
            </div>
          </article>
        ))}
      </div>

      {showForm && (
        <form
          className="tg-form tg-address-form"
          onSubmit={save}
        >
          <h3>
            {editingId
              ? "Edit address"
              : "New delivery address"}
          </h3>

          <label>
            Address label

            <input
              value={form.label}
              onChange={(event) =>
                setField("label", event.target.value)
              }
              maxLength={50}
              required
            />
          </label>

          <label>
            Recipient name

            <input
              value={form.recipient_name}
              onChange={(event) =>
                setField(
                  "recipient_name",
                  event.target.value,
                )
              }
              maxLength={150}
              required
            />
          </label>

          <label>
            Address line 1

            <input
              value={form.address_line1}
              onChange={(event) =>
                setField(
                  "address_line1",
                  event.target.value,
                )
              }
              maxLength={255}
              required
            />
          </label>

          <label>
            Address line 2

            <input
              value={form.address_line2 || ""}
              onChange={(event) =>
                setField(
                  "address_line2",
                  event.target.value || null,
                )
              }
              maxLength={255}
            />
          </label>

          <label>
            Landmark

            <input
              value={form.landmark || ""}
              onChange={(event) =>
                setField(
                  "landmark",
                  event.target.value || null,
                )
              }
              maxLength={150}
            />
          </label>

          <label>
            Postal code

            <input
              value={form.postal_code || ""}
              onChange={(event) =>
                setField(
                  "postal_code",
                  event.target.value || null,
                )
              }
              maxLength={10}
            />
          </label>

          <label>
            City

            <select
              value={form.city}
              onChange={(event) =>
                setField(
                  "city",
                  event.target.value as City,
                )
              }
            >
              {CITIES.map((city) => (
                <option key={city}>{city}</option>
              ))}
            </select>
          </label>

          <div className="tg-coordinate-grid">
            <label>
              Latitude

              <input
                type="number"
                step="0.000001"
                min="-90"
                max="90"
                value={form.latitude}
                onChange={(event) =>
                  setField(
                    "latitude",
                    event.target.value,
                  )
                }
                required
              />
            </label>

            <label>
              Longitude

              <input
                type="number"
                step="0.000001"
                min="-180"
                max="180"
                value={form.longitude}
                onChange={(event) =>
                  setField(
                    "longitude",
                    event.target.value,
                  )
                }
                required
              />
            </label>
          </div>

          <p className="tg-muted">
            Enter the delivery location coordinates for
            accurate simulated delivery estimates.
          </p>

          {!editingId && (
            <label className="tg-check">
              <input
                type="checkbox"
                checked={form.is_default}
                onChange={(event) =>
                  setField(
                    "is_default",
                    event.target.checked,
                  )
                }
              />
              Set as default address
            </label>
          )}

          <div className="tg-actions">
            <button
              className="tg-primary"
              type="submit"
              disabled={busy}
            >
              {busy ? "Saving..." : "Save address"}
            </button>

            <button
              className="tg-secondary"
              type="button"
              onClick={resetForm}
              disabled={busy}
            >
              Cancel
            </button>
          </div>
        </form>
      )}
    </section>
  );
}