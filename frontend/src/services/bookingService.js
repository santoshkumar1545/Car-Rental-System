import apiClient from "./api";

export async function fetchVehicleAvailability(vehicleId) {
  const res = await apiClient.get(`/bookings/vehicles/${vehicleId}/availability`);
  return res.data?.data;
}

export async function createBooking(payload) {
  const res = await apiClient.post("/bookings", payload);
  return res.data?.data;
}

export async function fetchMyBookings() {
  const res = await apiClient.get("/bookings/me");
  return res.data?.data || [];
}

export async function fetchBookingById(bookingId) {
  const res = await apiClient.get(`/bookings/${bookingId}`);
  return res.data?.data;
}

export async function cancelBooking(bookingId, reason) {
  const res = await apiClient.post(`/bookings/${bookingId}/cancel`, { reason });
  return res.data?.data;
}

export async function extendBooking(bookingId, additionalHours) {
  const res = await apiClient.post(`/bookings/${bookingId}/extend`, {
    additional_hours: additionalHours,
  });
  return res.data?.data;
}

export async function adminFetchBookings(params = {}) {
  const cleanParams = Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== "" && v !== null && v !== undefined)
  );
  const res = await apiClient.get("/bookings", { params: cleanParams });
  return res.data?.data || [];
}

export async function adminUpdateBookingStatus(bookingId, status, remarks = "") {
  const res = await apiClient.patch(`/bookings/${bookingId}/status`, {
    status,
    remarks: remarks || null,
  });
  return res.data?.data;
}
