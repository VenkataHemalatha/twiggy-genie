import axios from "axios";

import { useAuthStore } from "../features/auth/authStore";

import type {
  Address,
  AddressInput,
  Allergen,
  LoginRequest,
  PreferenceInput,
  Preferences,
  RegisterRequest,
  TokenResponse,
  User,
} from "../types/account";

const configuredUrl =
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000";

const normalizedUrl = configuredUrl.replace(/\/+$/, "");

const apiBaseUrl = normalizedUrl.endsWith("/api")
  ? normalizedUrl
  : `${normalizedUrl}/api`;

export const accountApi = axios.create({
  baseURL: apiBaseUrl,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
  },
});

accountApi.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token;

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

accountApi.interceptors.response.use(
  (response) => response,
  (error) => {
    if (
      error.response?.status === 401 &&
      useAuthStore.getState().token
    ) {
      useAuthStore.getState().clearSession();
    }

    return Promise.reject(error);
  },
);

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;

    if (typeof detail === "string") {
      return detail;
    }

    if (Array.isArray(detail)) {
      return detail
        .map((item) => item.msg || "Invalid input")
        .join("; ");
    }

    if (!error.response) {
      return "Unable to connect to the backend.";
    }
  }

  return "Something went wrong. Please try again.";
}

export async function register(
  payload: RegisterRequest,
): Promise<TokenResponse> {
  const response = await accountApi.post<TokenResponse>(
    "/auth/register",
    payload,
  );

  return response.data;
}

export async function login(
  payload: LoginRequest,
): Promise<TokenResponse> {
  const response = await accountApi.post<TokenResponse>(
    "/auth/login",
    payload,
  );

  return response.data;
}

export async function logout(): Promise<void> {
  await accountApi.post("/auth/logout");
}

export async function getCurrentUser(): Promise<User> {
  const response = await accountApi.get<User>("/auth/me");

  return response.data;
}

export async function getPreferences(): Promise<Preferences> {
  const response = await accountApi.get<Preferences>(
    "/users/me/preferences",
  );

  return response.data;
}

export async function updatePreferences(
  payload: PreferenceInput,
): Promise<Preferences> {
  const response = await accountApi.put<Preferences>(
    "/users/me/preferences",
    payload,
  );

  return response.data;
}

export async function getAllergens(): Promise<Allergen[]> {
  const response = await accountApi.get<Allergen[]>(
    "/allergens",
  );

  return response.data;
}

export async function getAddresses(): Promise<Address[]> {
  const response = await accountApi.get<Address[]>(
    "/addresses",
  );

  return response.data;
}

export async function createAddress(
  payload: AddressInput,
): Promise<Address> {
  const response = await accountApi.post<Address>(
    "/addresses",
    payload,
  );

  return response.data;
}

export async function updateAddress(
  id: string,
  payload: Omit<AddressInput, "is_default">,
): Promise<Address> {
  const response = await accountApi.patch<Address>(
    `/addresses/${id}`,
    payload,
  );

  return response.data;
}

export async function deleteAddress(
  id: string,
): Promise<void> {
  await accountApi.delete(`/addresses/${id}`);
}

export async function setDefaultAddress(
  id: string,
): Promise<Address> {
  const response = await accountApi.put<Address>(
    `/addresses/${id}/default`,
  );

  return response.data;
}