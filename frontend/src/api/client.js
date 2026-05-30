import axios from "axios";
import { useAuthStore } from "../composables/useAuthStore";

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
});

apiClient.interceptors.request.use((config) => {
  const authStore = useAuthStore();
  if (authStore.state.token) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${authStore.state.token}`;
  }
  return config;
});
