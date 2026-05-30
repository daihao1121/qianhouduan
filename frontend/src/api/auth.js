import { apiClient } from "./client";

export async function loginApi(username, password) {
  const response = await apiClient.post("/api/auth/login", { username, password });
  return response.data;
}

export async function registerApi(username, password) {
  const response = await apiClient.post("/api/auth/register", { username, password });
  return response.data;
}

export async function meApi() {
  const response = await apiClient.get("/api/auth/me");
  return response.data;
}
