import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

export const TOKEN_STORAGE = {
  ACCESS: "driveease_access_token",
  REFRESH: "driveease_refresh_token",
};

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE.ACCESS);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshPromise = null;

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const isAuthRoute =
      originalRequest?.url?.includes("/auth/login") ||
      originalRequest?.url?.includes("/auth/register") ||
      originalRequest?.url?.includes("/auth/refresh");

    if (
      error.response?.status === 401 &&
      !originalRequest?._retry &&
      !isAuthRoute
    ) {
      const refreshToken = localStorage.getItem(TOKEN_STORAGE.REFRESH);
      if (refreshToken) {
        originalRequest._retry = true;
        try {
          if (!refreshPromise) {
            refreshPromise = axios
              .post(`${API_BASE_URL}/auth/refresh`, { refresh_token: refreshToken })
              .finally(() => {
                refreshPromise = null;
              });
          }
          const res = await refreshPromise;
          const tokenData = res.data?.data;
          if (tokenData?.access_token) {
            localStorage.setItem(TOKEN_STORAGE.ACCESS, tokenData.access_token);
            localStorage.setItem(TOKEN_STORAGE.REFRESH, tokenData.refresh_token);
            originalRequest.headers.Authorization = `Bearer ${tokenData.access_token}`;
            return apiClient(originalRequest);
          }
        } catch {
          localStorage.removeItem(TOKEN_STORAGE.ACCESS);
          localStorage.removeItem(TOKEN_STORAGE.REFRESH);
        }
      }
    }
    return Promise.reject(error);
  }
);

export function extractApiError(error, fallback = "Something went wrong. Please try again.") {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  const message = error?.response?.data?.message || error?.message;
  return message || fallback;
}

export default apiClient;
