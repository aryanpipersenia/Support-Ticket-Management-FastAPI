import axios from "axios";

// In development the Vite proxy forwards "/api" to the FastAPI backend, so a
// relative base URL works out of the box. Set VITE_API_BASE to target a
// deployed API instead.
const API_BASE = import.meta.env.VITE_API_BASE ?? "/api/v1";

export const TOKEN_KEY = "supportdesk.token";

export const api = axios.create({ baseURL: API_BASE });

// Attach the bearer token (if any) to every outgoing request.
api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Normalise backend errors ({"detail": ...}) into a plain string. A 401 means
// the token is missing/expired: drop it so the app falls back to the login page.
export function extractError(error) {
  const response = error?.response;
  if (response?.status === 401) {
    localStorage.removeItem(TOKEN_KEY);
  }
  const detail = response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => item?.msg ?? JSON.stringify(item))
      .join("; ");
  }
  return error?.message ?? "Something went wrong";
}
