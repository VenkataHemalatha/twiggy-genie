export type Diet =
  | "veg"
  | "jain"
  | "eggetarian"
  | "nonveg";

export type City =
  | "Bengaluru"
  | "Mumbai"
  | "Delhi"
  | "Hyderabad"
  | "Chennai"
  | "Pune";

export const CITIES: City[] = [
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Hyderabad",
  "Chennai",
  "Pune",
];

export const DIETS: {
  value: Diet;
  label: string;
}[] = [
  { value: "veg", label: "Vegetarian" },
  { value: "jain", label: "Jain" },
  { value: "eggetarian", label: "Eggetarian" },
  { value: "nonveg", label: "Non-vegetarian" },
];

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_eval_user: boolean;
  created_at: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest extends LoginRequest {
  full_name: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface PreferenceInput {
  diet: Diet;
  city: City;
  default_budget: string;
  allergens: string[];
}

export interface Preferences extends PreferenceInput {
  user_id: string;
  version: number;
}

export interface Allergen {
  id: number;
  code: string;
  display_name: string;
}

export interface AddressInput {
  label: string;
  recipient_name: string;
  address_line1: string;
  address_line2: string | null;
  landmark: string | null;
  postal_code: string | null;
  city: City;
  latitude: string;
  longitude: string;
  is_default: boolean;
}

export interface Address extends AddressInput {
  id: string;
  user_id: string;
  is_active: boolean;
  version: number;
}