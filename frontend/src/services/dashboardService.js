import apiClient from "./api";

export async function fetchCustomerDashboard() {
  const res = await apiClient.get("/dashboard/customer");
  return res.data?.data;
}

export async function markNotificationRead(notificationId) {
  const res = await apiClient.patch(`/dashboard/notifications/${notificationId}/read`);
  return res.data?.data;
}

export async function markAllNotificationsRead() {
  const res = await apiClient.post("/dashboard/notifications/read-all");
  return res.data?.data;
}
