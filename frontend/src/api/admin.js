import { apiClient } from "./client";

export async function listUsersApi() {
  const response = await apiClient.get("/api/admin/users");
  return response.data;
}

export async function updateUserStatusApi(userId, status) {
  const response = await apiClient.patch(`/api/admin/users/${userId}/status`, { status });
  return response.data;
}

export async function resetUserPasswordApi(userId, newPassword) {
  const response = await apiClient.patch(`/api/admin/users/${userId}/reset-password`, {
    new_password: newPassword,
  });
  return response.data;
}

export async function getUserHistoryApi(userId) {
  const response = await apiClient.get(`/api/admin/users/${userId}/history`);
  return response.data;
}

export async function deleteUserApi(userId) {
  const response = await apiClient.delete(`/api/admin/users/${userId}`);
  return response.data;
}
