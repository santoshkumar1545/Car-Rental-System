import apiClient from "./api";

export async function fetchAdminAnalytics() {
  const res = await apiClient.get("/admin/analytics");
  return res.data?.data;
}

export async function fetchAdminFinance() {
  const res = await apiClient.get("/admin/finance");
  return res.data?.data;
}

export async function fetchAdminCustomers(search = "") {
  const res = await apiClient.get("/admin/customers", {
    params: search ? { search } : {},
  });
  return res.data?.data || [];
}

export async function fetchCustomerBookingHistory(userId) {
  const res = await apiClient.get(`/admin/customers/${userId}/bookings`);
  return res.data?.data || [];
}

export async function verifyCustomerLicence(userId, isVerified) {
  const res = await apiClient.patch(`/admin/customers/${userId}/verify-licence`, {
    is_verified: isVerified,
  });
  return res.data?.data;
}

export async function updateCustomerStatus(userId, isActive) {
  const res = await apiClient.patch(`/admin/customers/${userId}/status`, {
    is_active: isActive,
  });
  return res.data?.data;
}

export async function fetchMaintenanceRecords() {
  const res = await apiClient.get("/admin/maintenance");
  return res.data?.data || [];
}

export async function scheduleMaintenance(payload) {
  const res = await apiClient.post("/admin/maintenance", payload);
  return res.data?.data;
}

export async function updateMaintenance(recordId, payload) {
  const res = await apiClient.patch(`/admin/maintenance/${recordId}`, payload);
  return res.data?.data;
}

export async function adminRefundPayment(paymentId, payload = {}) {
  const res = await apiClient.post(`/payments/${paymentId}/refund`, payload);
  return res.data?.data;
}
